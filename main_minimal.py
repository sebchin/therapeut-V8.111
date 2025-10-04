# -*- coding: utf-8 -*-
import sys
import os
from PyQt5.QtWidgets import QApplication

# Configuration compatibilité PyInstaller
if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

# Ajouter modules au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'modules'))

def main():
    app = QApplication(sys.argv)
    
    try:
        from modules.ui_main_window import MainWindow
        window = MainWindow()
        window.show()
        return app.exec_()
    except Exception as e:
        print(f"Erreur: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())