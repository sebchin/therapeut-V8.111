# modules/debug_simulator.py
"""
Simulateur d'activité pour tests et debuggage.
- Simule l'activité d'un thérapeute sur 1 an (création/suppression de clients, RDV, factures, notes, tests)
- Logge chaque opération
- Vérifie invariants: RDV créés apparaissent dans appointments, factures liées existent, revenue_entries mises à jour
- Tue les opérations qui dépassent un timeout (simule kill de tâche gelée)

Usage:
    from modules.debug_simulator import DebugSimulator
    sim = DebugSimulator(db_manager, email_manager=None, help_manager=None)
    sim.run_simulation(days=365)

Note: Ce module est non-GUI et doit être exécuté dans un environnement de test (copie de la DB).
"""
from __future__ import annotations

import logging
import random
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

# Import project modules (assumes same package structure)
from modules.database import DatabaseManager

# Configure logger for simulator
logger = logging.getLogger("debug_simulator")
logger.setLevel(logging.DEBUG)
handler = logging.FileHandler("debug_simulator.log", encoding="utf-8")
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
handler.setFormatter(formatter)
logger.addHandler(handler)


class TimeoutException(Exception):
    pass


class DebugSimulator:
    """Simulateur d'activité d'un thérapeute pour tests automatisés."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None, seed: Optional[int] = None, working_dir: Optional[str] = None):
        self.db = db_manager or DatabaseManager()
        self.seed = seed or 12345
        random.seed(self.seed)
        self.working_dir = Path(working_dir) if working_dir else Path.cwd()
        self._stop_event = threading.Event()
        self._op_lock = threading.Lock()

    def _run_with_timeout(self, func, timeout=10, *args, **kwargs):
        """Run a function with timeout; raise TimeoutException if exceeds."""
        result_container = {}
        exc_container = {}

        def target():
            try:
                result_container['result'] = func(*args, **kwargs)
            except Exception as e:
                exc_container['exc'] = e

        t = threading.Thread(target=target)
        t.daemon = True
        t.start()
        t.join(timeout)
        if t.is_alive():
            logger.error(f"Operation timed out after {timeout}s and will be considered failed: {func.__name__}")
            raise TimeoutException(f"Operation {func.__name__} timed out")
        if 'exc' in exc_container:
            raise exc_container['exc']
        return result_container.get('result')

    def stop(self):
        self._stop_event.set()

    def _maybe_stop(self):
        if self._stop_event.is_set():
            raise TimeoutException("Simulator stopped")

    # High-level simulation steps
    def create_random_client(self):
        name = f"TestClient_{random.randint(1000,9999)}"
        email = f"{name.lower()}@example.test"
        phone = f"06{random.randint(10000000,99999999)}"
        client_id = self.db.add_client(name=name, address="", email=email, phone=phone)
        logger.info(f"create_random_client -> id={client_id} name={name}")
        return client_id

    def delete_client(self, client_id):
        ok = self.db.delete_client(client_id)
        logger.info(f"delete_client {client_id} -> {ok}")
        return ok

    def create_appointment_with_invoice(self, client_id, service_id=None, days_from_now=0):
        # Create simple appointment and linked invoice for a service
        start = datetime.now() + timedelta(days=days_from_now, hours=random.randint(8,17))
        end = start + timedelta(minutes=60)
        title = "Consultation"
        appt_id = self.db.add_appointment(client_id, title, start.isoformat(), end.isoformat())
        logger.info(f"create_appointment -> appt_id={appt_id} for client={client_id}")

        # Create invoice for this appointment/service
        invoice_number = f"SIM-{int(time.time())}-{random.randint(100,999)}"
        amount = round(random.uniform(40.0, 120.0), 2)
        inv_id = self.db.add_invoice(client_id, invoice_number, amount, datetime.now().date().isoformat(), notes=f"SrvId:{service_id}")
        logger.info(f"create_invoice -> id={inv_id} number={invoice_number} amount={amount}")

        # Optionally mark paid and create revenue entry
        if random.random() < 0.7:
            self.db.update_invoice_status(inv_id, 'paid')
            # Add revenue_entries
            self.db.get_client_by_id(client_id)
            client = self.db.get_client_by_id(client_id)
            client_name = client.get('name') if client else 'Unknown'
            self.db.get_connection().cursor().execute(
                "INSERT INTO revenue_entries (date, amount, client_name, service_description, invoice_number) VALUES (?, ?, ?, ?, ?)",
                (datetime.now().date().isoformat(), amount, client_name, 'Consultation', invoice_number)
            )
            self.db.get_connection().commit()
            logger.info(f"invoice marked paid and revenue entry added for invoice {inv_id}")

        return appt_id, inv_id

    def create_note_for_client(self, client_id, template_id=None):
        note_id = self.db.add_session_note(client_id, template_id or 0, note_data="Note simulée")
        logger.info(f"create_note_for_client -> note_id={note_id} client={client_id}")
        return note_id

    def create_test_result(self, client_id):
        test_id = self.db.add_test_result(client_id, test_name="SIM_TEST", test_data='{}')
        logger.info(f"create_test_result -> test_id={test_id} client={client_id}")
        return test_id

    def run_simulation(self, days=365, actions_per_day=5, max_operation_time=8):
        """Main entry: simulate 'days' days of activity, with actions_per_day random operations per day."""
        start_date = datetime.now()
        logger.info(f"Starting simulation for {days} days, seed={self.seed}")
        created_clients = []
        created_invoices = []

        try:
            for d in range(days):
                self._maybe_stop()
                day = start_date + timedelta(days=d)
                for a in range(actions_per_day):
                    self._maybe_stop()
                    op_type = random.choice(['create_client','create_appointment','create_note','create_test','delete_client'])

                    try:
                        if op_type == 'create_client':
                            client_id = self._run_with_timeout(self.create_random_client, timeout=max_operation_time)
                            if client_id:
                                created_clients.append(client_id)

                        elif op_type == 'create_appointment':
                            if not created_clients:
                                continue
                            client_id = random.choice(created_clients)
                            appt_id, inv_id = self._run_with_timeout(self.create_appointment_with_invoice, timeout=max_operation_time, client_id=client_id, days_from_now=0)
                            created_invoices.append(inv_id)

                        elif op_type == 'create_note':
                            if not created_clients:
                                continue
                            client_id = random.choice(created_clients)
                            self._run_with_timeout(self.create_note_for_client, timeout=max_operation_time, client_id=client_id)

                        elif op_type == 'create_test':
                            if not created_clients:
                                continue
                            client_id = random.choice(created_clients)
                            self._run_with_timeout(self.create_test_result, timeout=max_operation_time, client_id=client_id)

                        elif op_type == 'delete_client':
                            if not created_clients:
                                continue
                            client_id = random.choice(created_clients)
                            ok = self._run_with_timeout(self.delete_client, timeout=max_operation_time, client_id=client_id)
                            if ok:
                                try:
                                    created_clients.remove(client_id)
                                except ValueError:
                                    pass

                    except TimeoutException as te:
                        logger.error(f"Operation timeout: {te}")
                    except Exception as e:
                        logger.exception(f"Operation failed: {e}")

                # Periodic invariant checks per day
                try:
                    self._run_with_timeout(self._invariant_checks, timeout=max_operation_time)
                except TimeoutException:
                    logger.error("Invariant checks timed out")
                time.sleep(0.01)  # small sleep to avoid hogging CPU in rapid simulations

        except TimeoutException:
            logger.warning("Simulation stopped by timeout/stop event")
        except Exception:
            logger.exception("Unhandled exception in simulation")

        logger.info("Simulation completed")
        return {'clients_created': len(created_clients), 'invoices_created': len(created_invoices)}

    def _invariant_checks(self):
        """Run quick checks:
        - For each appointment, the appointment exists in DB
        - For recent invoices, if status paid then there is a revenue_entries row
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()

        # Check appointments refer to valid clients
        cursor.execute("SELECT id, client_id FROM appointments LIMIT 100")
        for row in cursor.fetchall():
            cid = row['client_id']
            cursor.execute("SELECT id FROM clients WHERE id = ?", (cid,))
            if not cursor.fetchone():
                logger.error(f"Invariant failure: appointment {row['id']} references missing client {cid}")

        # Check invoices
        cursor.execute("SELECT id, invoice_number, status FROM invoices LIMIT 200")
        for inv in cursor.fetchall():
            if inv['status'] == 'paid':
                cursor.execute("SELECT id FROM revenue_entries WHERE invoice_number = ?", (inv['invoice_number'],))
                if not cursor.fetchone():
                    logger.error(f"Invariant failure: paid invoice {inv['id']} has no revenue entry")

    logger.debug("Invariant checks OK")
