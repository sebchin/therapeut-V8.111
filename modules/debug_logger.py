# modules/debug_logger.py
"""
Système de logging et de débogage avancé pour le gestionnaire thérapeute.
Fournit un logging centralisé, un moniteur de performance et un système de détection de freeze.
"""

import logging
import logging.handlers
import threading
import time
import traceback
import psutil
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from pathlib import Path
from collections import defaultdict, deque
import json

class PerformanceMonitor:
    """Moniteur de performance pour détecter les opérations lentes."""
    
    def __init__(self, threshold_seconds: float = 1.0):
        self.threshold = threshold_seconds
        self.operations = defaultdict(list)
        self.lock = threading.Lock()
        
    def start_operation(self, operation_name: str) -> str:
        """Démarre le monitoring d'une opération."""
        operation_id = f"{operation_name}_{int(time.time() * 1000)}"
        with self.lock:
            self.operations[operation_id] = {
                'name': operation_name,
                'start_time': time.time(),
                'thread_id': threading.get_ident()
            }
        return operation_id
    
    def end_operation(self, operation_id: str) -> float:
        """Termine le monitoring d'une opération et retourne la durée."""
        end_time = time.time()
        with self.lock:
            if operation_id in self.operations:
                operation = self.operations[operation_id]
                duration = end_time - operation['start_time']
                operation['end_time'] = end_time
                operation['duration'] = duration
                
                # Garder seulement les 100 dernières opérations
                if len(self.operations) > 100:
                    oldest_key = min(self.operations.keys(), 
                                   key=lambda k: self.operations[k]['start_time'])
                    del self.operations[oldest_key]
                
                return duration
        return 0.0
    
    def get_slow_operations(self) -> List[Dict]:
        """Retourne les opérations qui ont dépassé le seuil."""
        with self.lock:
            slow_ops = []
            for op_id, op_data in self.operations.items():
                if op_data.get('duration', 0) > self.threshold:
                    slow_ops.append({
                        'id': op_id,
                        'name': op_data['name'],
                        'duration': op_data['duration'],
                        'thread_id': op_data['thread_id']
                    })
            return slow_ops
    
    def get_operation_stats(self) -> Dict:
        """Retourne les statistiques des opérations."""
        with self.lock:
            if not self.operations:
                return {}
            
            durations = [op['duration'] for op in self.operations.values() 
                        if 'duration' in op]
            
            if not durations:
                return {}
            
            return {
                'total_operations': len(durations),
                'avg_duration': sum(durations) / len(durations),
                'max_duration': max(durations),
                'min_duration': min(durations),
                'slow_operations': len([d for d in durations if d > self.threshold])
            }

class FreezeDetector:
    """Détecteur de freeze basé sur le monitoring de l'interface utilisateur."""
    
    def __init__(self, check_interval: float = 2.0, freeze_threshold: float = 10.0):
        self.check_interval = check_interval
        self.freeze_threshold = freeze_threshold
        self.last_heartbeat = time.time()
        self.freeze_detected = False
        self.freeze_callbacks = []
        self.monitoring = False
        self.monitor_thread = None
        self.lock = threading.Lock()
        self.performance_monitor = None  # Sera initialisé plus tard si nécessaire
        
    def start_monitoring(self):
        """Démarre le monitoring de freeze."""
        if self.monitoring:
            return
            
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
    def stop_monitoring(self):
        """Arrête le monitoring de freeze."""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1.0)
            
    def heartbeat(self):
        """Signal que l'interface est responsive."""
        with self.lock:
            self.last_heartbeat = time.time()
            if self.freeze_detected:
                self.freeze_detected = False
                self._log_freeze_recovery()
    
    def add_freeze_callback(self, callback: Callable):
        """Ajoute un callback appelé lors de la détection d'un freeze."""
        self.freeze_callbacks.append(callback)
        
    def _monitor_loop(self):
        """Boucle de monitoring des freezes."""
        while self.monitoring:
            time.sleep(self.check_interval)
            
            with self.lock:
                time_since_heartbeat = time.time() - self.last_heartbeat
                
                if time_since_heartbeat > self.freeze_threshold and not self.freeze_detected:
                    self.freeze_detected = True
                    self._log_freeze_detection(time_since_heartbeat)
                    
                    # Appeler les callbacks
                    for callback in self.freeze_callbacks:
                        try:
                            callback(time_since_heartbeat)
                        except Exception as e:
                            print(f"Erreur dans callback freeze: {e}")
    
    def _log_freeze_detection(self, duration: float):
        """Log la détection d'un freeze avec détails complets."""
        logger = logging.getLogger('freeze_detector')
        logger.critical(f"FREEZE DÉTECTÉ: Interface non responsive depuis {duration:.1f}s")
        
        # Log des informations système
        try:
            process = psutil.Process()
            logger.critical(f"CPU usage: {process.cpu_percent()}%")
            logger.critical(f"Memory usage: {process.memory_info().rss / 1024 / 1024:.1f} MB")
            logger.critical(f"Threads: {process.num_threads()}")
            
            # Log des informations détaillées sur les threads
            try:
                import threading
                logger.critical(f"Threads actifs: {threading.active_count()}")
                for thread in threading.enumerate():
                    logger.critical(f"  - Thread {thread.name}: {thread.ident} (daemon: {thread.daemon})")
            except Exception as e:
                logger.error(f"Erreur récupération threads: {e}")
            
            # Log des opérations récentes (si performance_monitor disponible)
            try:
                if hasattr(self, 'performance_monitor') and self.performance_monitor:
                    slow_ops = self.performance_monitor.get_slow_operations()
                    if slow_ops:
                        logger.critical(f"Opérations lentes récentes: {len(slow_ops)}")
                        for op in slow_ops[-5:]:  # 5 dernières opérations lentes
                            logger.critical(f"  - {op['name']}: {op['duration']:.2f}s (Thread {op['thread_id']})")
                    
                    # Log des statistiques de performance
                    stats = self.performance_monitor.get_operation_stats()
                    if stats:
                        logger.critical(f"Stats performance: {stats['total_operations']} ops, "
                                      f"avg: {stats['avg_duration']:.3f}s, "
                                      f"max: {stats['max_duration']:.3f}s")
                else:
                    logger.debug("Performance monitor non initialisé")
            except Exception as e:
                logger.error(f"Erreur récupération stats performance: {e}")
            
            # Log de la stack trace complète (désactivé car trop coûteux)
            # La génération de stack trace peut elle-même causer des freezes
            logger.critical("Stack trace désactivée pour éviter les boucles de freeze")
            # try:
            #     import traceback
            #     logger.critical("STACK TRACE COMPLÈTE:")
            #     for line in traceback.format_stack():
            #         logger.critical(f"  {line.strip()}")
            # except Exception as e:
            #     logger.error(f"Erreur récupération stack trace: {e}")
                              
        except Exception as e:
            logger.error(f"Impossible de récupérer les infos système: {e}")
    
    def _log_freeze_recovery(self):
        """Log la récupération d'un freeze."""
        logger = logging.getLogger('freeze_detector')
        logger.info("FREEZE RÉSOLU: Interface responsive à nouveau")

class DebugLogger:
    """Logger centralisé avec fonctionnalités de debug avancées."""
    
    def __init__(self, log_dir: str = "logs", max_file_size: int = 10 * 1024 * 1024):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.max_file_size = max_file_size
        
        # Configuration du logging
        self._setup_logging()
        
        # Moniteurs
        self.performance_monitor = PerformanceMonitor()
        self.freeze_detector = FreezeDetector()
        
        # Buffer pour les logs récents
        self.recent_logs = deque(maxlen=1000)
        
        # Statistiques
        self.stats = {
            'total_logs': 0,
            'errors': 0,
            'warnings': 0,
            'freezes_detected': 0
        }
        
    def _setup_logging(self):
        """Configure le système de logging."""
        # Logger principal
        self.main_logger = logging.getLogger('therapeute')
        self.main_logger.setLevel(logging.DEBUG)
        
        # Formatter détaillé
        detailed_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)-20s | %(funcName)-15s:%(lineno)-4d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Handler pour fichier principal
        main_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / 'therapeute.log',
            maxBytes=self.max_file_size,
            backupCount=5,
            encoding='utf-8'
        )
        main_handler.setFormatter(detailed_formatter)
        main_handler.setLevel(logging.DEBUG)
        self.main_logger.addHandler(main_handler)
        
        # Handler pour erreurs critiques
        error_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / 'errors.log',
            maxBytes=self.max_file_size,
            backupCount=3,
            encoding='utf-8'
        )
        error_handler.setFormatter(detailed_formatter)
        error_handler.setLevel(logging.ERROR)
        self.main_logger.addHandler(error_handler)
        
        # Handler pour performance
        perf_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / 'performance.log',
            maxBytes=self.max_file_size,
            backupCount=2,
            encoding='utf-8'
        )
        perf_handler.setFormatter(detailed_formatter)
        perf_handler.setLevel(logging.INFO)
        
        perf_logger = logging.getLogger('performance')
        perf_logger.addHandler(perf_handler)
        perf_logger.setLevel(logging.INFO)
        
        # Handler pour freeze detection
        freeze_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / 'freeze.log',
            maxBytes=self.max_file_size,
            backupCount=2,
            encoding='utf-8'
        )
        freeze_handler.setFormatter(detailed_formatter)
        freeze_handler.setLevel(logging.INFO)
        
        freeze_logger = logging.getLogger('freeze_detector')
        freeze_logger.addHandler(freeze_handler)
        freeze_logger.setLevel(logging.INFO)
        
        # Handler console pour debug
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(
            '%(asctime)s | %(levelname)s | %(name)s | %(message)s'
        ))
        console_handler.setLevel(logging.INFO)
        self.main_logger.addHandler(console_handler)
        
    def get_logger(self, name: str) -> logging.Logger:
        """Retourne un logger pour un module spécifique."""
        logger = logging.getLogger(f'therapeute.{name}')
        return logger
    
    def log_operation(self, operation_name: str):
        """Décorateur pour logger les opérations avec monitoring de performance."""
        def decorator(func: Callable):
            def wrapper(*args, **kwargs):
                operation_id = self.performance_monitor.start_operation(operation_name)
                logger = self.get_logger('operations')
                
                try:
                    logger.debug(f"Début {operation_name}")
                    result = func(*args, **kwargs)
                    duration = self.performance_monitor.end_operation(operation_id)
                    
                    if duration > 1.0:  # Opération lente
                        logger.warning(f"Opération lente: {operation_name} a pris {duration:.2f}s")
                    else:
                        logger.debug(f"Fin {operation_name} en {duration:.3f}s")
                    
                    return result
                    
                except Exception as e:
                    duration = self.performance_monitor.end_operation(operation_id)
                    logger.error(f"Erreur dans {operation_name} après {duration:.3f}s: {e}")
                    logger.error(f"Traceback: {traceback.format_exc()}")
                    raise
                    
            return wrapper
        return decorator
    
    def log_database_operation(self, operation: str, table: str = None, **kwargs):
        """Log spécialisé pour les opérations de base de données."""
        logger = self.get_logger('database')
        message = f"DB {operation}"
        if table:
            message += f" sur table {table}"
        if kwargs:
            message += f" | {kwargs}"
        logger.debug(message)
        
    def log_ui_operation(self, widget: str, action: str, **kwargs):
        """Log spécialisé pour les opérations d'interface utilisateur."""
        logger = self.get_logger('ui')
        message = f"UI {widget}.{action}"
        if kwargs:
            message += f" | {kwargs}"
        logger.debug(message)
        
    def log_error_with_context(self, error: Exception, context: Dict[str, Any] = None):
        """Log une erreur avec un contexte détaillé."""
        logger = self.get_logger('errors')
        
        error_info = {
            'error_type': type(error).__name__,
            'error_message': str(error),
            'traceback': traceback.format_exc(),
            'context': context or {},
            'timestamp': datetime.now().isoformat()
        }
        
        logger.error(f"ERREUR: {error_info}")
        self.stats['errors'] += 1
        
    def start_freeze_monitoring(self):
        """Démarre le monitoring des freezes."""
        self.freeze_detector.start_monitoring()
        self.main_logger.info("Monitoring des freezes démarré")
        
    def stop_freeze_monitoring(self):
        """Arrête le monitoring des freezes."""
        self.freeze_detector.stop_monitoring()
        self.main_logger.info("Monitoring des freezes arrêté")
        
    def heartbeat(self):
        """Signal que l'interface est responsive."""
        self.freeze_detector.heartbeat()
        
    def get_performance_stats(self) -> Dict:
        """Retourne les statistiques de performance."""
        return self.performance_monitor.get_operation_stats()
        
    def get_slow_operations(self) -> List[Dict]:
        """Retourne les opérations lentes."""
        return self.performance_monitor.get_slow_operations()
        
    def get_recent_logs(self, level: str = None, limit: int = 100) -> List[Dict]:
        """Retourne les logs récents."""
        logs = []
        for log_record in self.recent_logs:
            if level is None or log_record.get('level') == level:
                logs.append(log_record)
                if len(logs) >= limit:
                    break
        return logs
        
    def export_debug_info(self, filepath: str = None) -> str:
        """Exporte toutes les informations de debug dans un fichier."""
        if filepath is None:
            filepath = self.log_dir / f"debug_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        debug_info = {
            'timestamp': datetime.now().isoformat(),
            'stats': self.stats,
            'performance_stats': self.get_performance_stats(),
            'slow_operations': self.get_slow_operations(),
            'recent_logs': list(self.recent_logs),
            'system_info': {
                'cpu_count': psutil.cpu_count(),
                'memory_total': psutil.virtual_memory().total,
                'memory_available': psutil.virtual_memory().available,
                'disk_usage': psutil.disk_usage('/').percent if os.name != 'nt' else psutil.disk_usage('C:').percent
            }
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(debug_info, f, indent=2, ensure_ascii=False)
            
        return str(filepath)

# Instance globale
debug_logger = DebugLogger()

# Fonctions de convenance
def get_logger(name: str) -> logging.Logger:
    """Retourne un logger pour un module."""
    return debug_logger.get_logger(name)

def log_operation(operation_name: str):
    """Décorateur pour logger les opérations."""
    return debug_logger.log_operation(operation_name)

def log_database_operation(operation: str, table: str = None, **kwargs):
    """Log une opération de base de données."""
    debug_logger.log_database_operation(operation, table, **kwargs)

def log_ui_operation(widget: str, action: str, **kwargs):
    """Log une opération d'interface."""
    debug_logger.log_ui_operation(widget, action, **kwargs)

def log_error_with_context(error: Exception, context: Dict[str, Any] = None):
    """Log une erreur avec contexte."""
    debug_logger.log_error_with_context(error, context)

def start_freeze_monitoring():
    """Démarre le monitoring des freezes."""
    debug_logger.start_freeze_monitoring()

def stop_freeze_monitoring():
    """Arrête le monitoring des freezes."""
    debug_logger.stop_freeze_monitoring()

def heartbeat():
    """Signal que l'interface est responsive."""
    debug_logger.heartbeat()

def get_debug_stats() -> Dict:
    """Retourne les statistiques de debug."""
    return {
        'performance': debug_logger.get_performance_stats(),
        'slow_operations': debug_logger.get_slow_operations(),
        'stats': debug_logger.stats
    }
