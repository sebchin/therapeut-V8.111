# Thérapeute V8.1.11

Une application de gestion complète pour thérapeutes, développée en Python avec PyQt5.

## 📋 Description

Thérapeute est une application de bureau moderne conçue spécialement pour les professionnels de la santé mentale. Elle offre une interface intuitive pour gérer efficacement votre cabinet thérapeutique.

## ✨ Fonctionnalités

### 🎨 Interface Moderne
- Interface utilisateur moderne et intuitive
- Système de thèmes (5 thèmes disponibles)
- Design responsive et accessible

### 👥 Gestion des Clients
- Base de données complète des clients
- Historique des séances
- Gestion des informations personnelles

### 📅 Planification
- Calendrier intégré pour les rendez-vous
- Gestion des créneaux horaires
- Notifications et rappels

### 💰 Facturation et Comptabilité
- Génération automatique de factures
- Livre de recettes redesigné
- Suivi des revenus et dépenses
- Rapports financiers détaillés

### 📊 Outils Thérapeutiques
- Tests psychologiques intégrés
- Générateur de rapports
- Modèles de documents personnalisables
- Système de notes et annotations

### 📧 Communication
- Envoi d'emails automatiques
- Confirmations de rendez-vous
- Notifications personnalisées

## 🚀 Installation

### Prérequis
- Python 3.7 ou supérieur
- PyQt5

### Installation des dépendances
```bash
pip install -r requirements.txt
```

### Lancement de l'application
```bash
python main.py
```

## 📦 Dépendances

- **PyQt5** >= 5.15.0 - Interface graphique
- **matplotlib** >= 3.5.0 - Graphiques et visualisations
- **reportlab** >= 3.6.0 - Génération de PDF
- **Jinja2** >= 3.1.0 - Templates
- **cryptography** >= 3.4.0 - Sécurité
- **python-docx** >= 0.8.11 - Traitement de documents Word
- **psutil** >= 5.8.0 - Informations système

## 🏗️ Structure du Projet

```
Therapeute-8.1.11/
├── main.py                 # Point d'entrée principal
├── modules/                # Modules de l'application
│   ├── ui/                 # Interface utilisateur
│   ├── database.py         # Gestion de la base de données
│   ├── email_manager.py    # Gestion des emails
│   └── ...
├── styles/                 # Fichiers de styles et thèmes
├── data/                   # Données et configurations
│   ├── templates/          # Modèles de documents
│   └── tests_definitions/  # Définitions de tests
├── requirements.txt        # Dépendances Python
└── README.md              # Documentation
```

## 🔧 Compilation

Le projet peut être compilé en exécutable autonome :

### Windows
```bash
# Compilation simple
build_simple.bat

# Compilation onefile
build_onefile.bat
```

### PowerShell
```bash
# Compilation onefile avec PowerShell
build_onefile.ps1
```

## 📝 Licence

Ce projet est sous licence libre. Voir le fichier `LICENSE.txt` pour plus de détails.

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à :
- Signaler des bugs
- Proposer de nouvelles fonctionnalités
- Améliorer la documentation
- Soumettre des pull requests

## 📞 Support

Pour toute question ou problème, veuillez créer une issue sur ce dépôt GitHub.

## 🔄 Version

**Version actuelle :** 8.1.11  
**Dernière mise à jour :** 29/09/2025

---

*Développé avec ❤️ pour la communauté thérapeutique*
