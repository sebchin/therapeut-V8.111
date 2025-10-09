# Spécifications Techniques et Fonctionnelles - Thérapeute V8.1.11

Ce document détaille l'architecture, le modèle de données, la logique métier et l'interface utilisateur de l'application "Thérapeute V8.1.11". Il a pour but de servir de cahier des charges pour une migration vers une nouvelle plateforme technologique.

## 1. Modèle de Données (Schéma de la Base de Données)

L'application utilise une base de données SQLite locale (`theradb.db`) pour stocker toutes les données. Le schéma est défini et géré dans `modules/database.py`. Il inclut des migrations pour faire évoluer la structure au fil des versions.

### Table `clients`
- **Rôle :** Stocke les informations sur les clients/patients du thérapeute. C'est la table centrale pour les données liées aux patients.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique du client.
    - `name` (TEXT NOT NULL UNIQUE) : Nom complet du client.
    - `civility` (TEXT) : Civilité (ex: "Monsieur", "Madame").
    - `address` (TEXT) : Adresse postale.
    - `email` (TEXT) : Adresse email.
    - `phone` (TEXT) : Numéro de téléphone.
    - `initial_consultation_date` (TEXT) : Date de la première consultation (format ISO).
    - `notes` (TEXT) : Notes générales sur le client.
    - `is_archived` (BOOLEAN) : Indicateur si le client est archivé (0 ou 1).
    - `created_at` (TIMESTAMP) : Date de création de l'enregistrement.

### Table `sessions`
- **Rôle :** Stocke les notes de séance pour chaque client.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique de la séance.
    - `client_id` (INTEGER) : Clé étrangère vers `clients(id)`.
    - `date` (TEXT NOT NULL) : Date de la séance (format ISO).
    - `note_data` (TEXT) : Données de la note au format JSON, basées sur un modèle (`note_templates`).
    - `template_id` (INTEGER) : Clé étrangère vers `note_templates(id)`.
    - `created_at` (TIMESTAMP) : Date de création.
- **Relation :** N-1 avec `clients`.

### Table `tests`
- **Rôle :** Stocke les résultats des tests psychologiques passés par les clients.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique du résultat de test.
    - `client_id` (INTEGER) : Clé étrangère vers `clients(id)`.
    - `test_name` (TEXT NOT NULL) : Nom du test.
    - `test_data` (TEXT) : Résultats du test au format JSON.
    - `date` (TEXT NOT NULL) : Date de passation du test (format ISO).
    - `created_at` (TIMESTAMP) : Date de création.
- **Relation :** N-1 avec `clients`.

### Table `invoices`
- **Rôle :** Gère les factures émises pour les clients.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique de la facture.
    - `client_id` (INTEGER) : Clé étrangère vers `clients(id)`.
    - `invoice_number` (TEXT UNIQUE) : Numéro de la facture.
    - `amount` (REAL NOT NULL) : Montant de la facture.
    - `date` (TEXT NOT NULL) : Date d'émission de la facture (format ISO).
    - `status` (TEXT) : Statut ('pending', 'paid', 'cancelled', 'overdue').
    - `notes` (TEXT) : Notes (contient souvent la description de la prestation).
    - `created_at` (TIMESTAMP) : Date de création.
- **Relation :** N-1 avec `clients`.

### Table `objectives`
- **Rôle :** Suit les objectifs thérapeutiques définis pour un client.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique de l'objectif.
    - `client_id` (INTEGER) : Clé étrangère vers `clients(id)`.
    - `objective_text` (TEXT NOT NULL) : Description de l'objectif.
    - `is_achieved` (BOOLEAN) : Indicateur si l'objectif est atteint.
    - `created_at` (TIMESTAMP) : Date de création.
- **Relation :** N-1 avec `clients`.

### Table `appointments`
- **Rôle :** Gère les rendez-vous des clients.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique du rendez-vous.
    - `client_id` (INTEGER) : Clé étrangère vers `clients(id)`.
    - `title` (TEXT NOT NULL) : Titre/motif du rendez-vous.
    - `start_time` (TEXT NOT NULL) : Date et heure de début (format ISO).
    - `end_time` (TEXT NOT NULL) : Date et heure de fin (format ISO).
    - `notes` (TEXT) : Notes sur le rendez-vous.
    - `reminder_sent` (BOOLEAN) : Indicateur si un rappel a été envoyé.
    - `reminder_2_days` (BOOLEAN) : Indicateur si un rappel doit être envoyé 2 jours avant.
    - `created_at` (TIMESTAMP) : Date de création.
- **Relation :** N-1 avec `clients`.

### Table `personal_events`
- **Rôle :** Gère les événements personnels du thérapeute (absences, formations, congés, etc.).
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique de l'événement.
    - `name` (TEXT NOT NULL) : Titre de l'événement.
    - `start_time` (TEXT NOT NULL) : Date et heure de début (format ISO).
    - `end_time` (TEXT NOT NULL) : Date et heure de fin (format ISO).
    - `notes` (TEXT) : Notes sur l'événement.
    - `event_type` (TEXT) : Type d'événement (ex: 'formation', 'congé').
    - `color` (TEXT) : Couleur associée à l'événement pour l'affichage dans l'agenda.

### Table `therapist_info`
- **Rôle :** Stocke les informations professionnelles du thérapeute, utilisées notamment pour la facturation.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique (une seule ligne attendue).
    - `name`, `address`, `phone`, `email` (TEXT) : Coordonnées du thérapeute.
    - `license_number` (TEXT) : Numéro de licence/ADELI.
    - `siret` (TEXT) : Numéro SIRET.
    - `rcp_info` (TEXT) : Informations sur l'assurance RCP.
    - `bank_info` (TEXT) : Coordonnées bancaires (RIB).
    - `tva_applicable` (BOOLEAN) : Assujettissement à la TVA.
    - `legal_form` (TEXT) : Forme juridique (ex: "Entreprise Individuelle").
    - `vat_number` (TEXT) : Numéro de TVA intracommunautaire.
    - `late_payment_mention` (TEXT) : Mention légale sur les pénalités de retard.

### Table `services`
- **Rôle :** Définit les prestations (services) proposées par le thérapeute.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique de la prestation.
    - `description` (TEXT NOT NULL) : Description de la prestation.
    - `default_price` (REAL NOT NULL) : Prix par défaut.
    - `duration_minutes` (INTEGER) : Durée par défaut en minutes.
    - `is_active` (BOOLEAN) : Indicateur si la prestation est active.

### Table `note_templates`
- **Rôle :** Stocke les modèles (structures) pour les notes de séance.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique du modèle.
    - `name` (TEXT NOT NULL UNIQUE) : Nom du modèle.
    - `structure` (TEXT NOT NULL) : Structure du modèle au format JSON (décrit les champs du formulaire de note).

### Table `revenue_book`
- **Rôle :** Livre des recettes officiel, conforme aux exigences BNC/RGPD. Chaque entrée correspond à un encaissement.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY AUTOINCREMENT) : Identifiant unique de la transaction.
    - `client_id` (INTEGER) : Clé étrangère vers `clients(id)`.
    - `invoice_reference` (TEXT NOT NULL) : Référence de la facture associée.
    - `amount` (REAL NOT NULL) : Montant encaissé.
    - `encash_date` (TEXT NOT NULL) : Date de l'encaissement (format ISO).
    - `payment_method` (TEXT NOT NULL) : Moyen de paiement (ex: "Chèque", "Virement").
    - `payment_reference` (TEXT) : Référence du paiement (n° de chèque, etc.).
    - `service_nature` (TEXT NOT NULL) : Nature de la prestation.
    - `notes` (TEXT) : Notes.
    - `status` (TEXT) : Statut ('valid', 'cancelled'). Permet la contre-passation sans suppression.
    - `cancelled_at` (TIMESTAMP) : Date d'annulation.
- **Relation :** N-1 avec `clients`.

### Table `expenses`
- **Rôle :** Gère les dépenses professionnelles.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique de la dépense.
    - `description` (TEXT) : Description.
    - `amount` (REAL) : Montant.
    - `date` (DATE) : Date de la dépense.
    - `category` (TEXT) : Catégorie (ex: "Loyer", "Fournitures").

### Table `expense_templates`
- **Rôle :** Stocke des modèles de dépenses récurrentes ou courantes.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique du modèle.
    - `name` (TEXT NOT NULL) : Nom du modèle.
    - `amount` (REAL) : Montant par défaut.
    - `category` (TEXT) : Catégorie par défaut.
    - `is_recurring` (BOOLEAN) : Charge récurrente.
    - `frequency` (TEXT) : Fréquence ('monthly', 'yearly').
    - `is_default` (BOOLEAN) : Modèle fourni par défaut par l'application.

### Table `social_contributions`
- **Rôle :** Suivi des cotisations sociales (ex: URSSAF).
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant unique.
    - `amount` (REAL) : Montant.
    - `period` (TEXT) : Période concernée (ex: "T1 2025").
    - `payment_date` (DATE) : Date de paiement.
    - `calculated_from_invoices` (BOOLEAN) : Montant calculé automatiquement depuis les factures.

### Table `app_settings`
- **Rôle :** Table clé-valeur pour divers paramètres de l'application.
- **Colonnes :**
    - `key` (TEXT PRIMARY KEY) : Clé unique (ex: `urssaf_rate`, `help_enabled`).
    - `value` (TEXT) : Valeur du paramètre.

### Table `email_config` et `smtp_settings`
- **Rôle :** Stocke la configuration pour l'envoi d'emails. `email_config` est la plus complète et semble être la version utilisée.
- **Colonnes (`email_config`) :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant.
    - `email` (TEXT NOT NULL) : Adresse email de l'expéditeur.
    - `password` (TEXT NOT NULL) : Mot de passe (devrait être chiffré).
    - `sender_name` (TEXT) : Nom de l'expéditeur.
    - `smtp_server` (TEXT NOT NULL) : Adresse du serveur SMTP.
    - `smtp_port` (INTEGER NOT NULL) : Port du serveur SMTP.
    - `use_tls` (BOOLEAN) : Utiliser TLS.
    - `confirmation_template` (TEXT) : Modèle de l'email de confirmation.

### Table `email_logs`
- **Rôle :** Journalise les envois d'emails.
- **Colonnes :**
    - `id` (INTEGER PRIMARY KEY) : Identifiant du log.
    - `appointment_id` (INTEGER) : Clé étrangère vers `appointments(id)`.
    - `email` (TEXT NOT NULL) : Email du destinataire.
    - `status` (TEXT NOT NULL) : Statut ('sent', 'failed').
    - `error_message` (TEXT) : Message d'erreur en cas d'échec.
    - `sent_at` (TIMESTAMP) : Date d'envoi.
- **Relation :** N-1 avec `appointments`.

### Tables Comptables Secondaires
- **`bank_account`**: Suivi du solde bancaire (balance, date).
- **`assets`**: Suivi des immobilisations (description, valeur, date d'achat).
- **`supplier_debts`**: Suivi des dettes fournisseurs (nom, montant, date d'échéance).
- **`revenue_entries`**: Ancienne table des revenus, probablement remplacée par `revenue_book` pour une meilleure conformité.

## 2. Logique Métier et Fonctionnalités

Cette section décrit le fonctionnement des principaux processus de l'application, en se basant sur l'analyse des modules "manager" et des méthodes de `DatabaseManager`.

### 2.1. Gestion Financière et Comptable (`financial_manager.py`)

Cette fonctionnalité est centrale et gère les aspects financiers du cabinet.

-   **Calcul des Cotisations Sociales (URSSAF) :**
    -   Le système calcule les cotisations sociales pour un trimestre donné en se basant sur le chiffre d'affaires (CA) des factures payées (`invoices` where `status` = 'paid').
    -   Il applique un taux fixe pour l'URSSAF (ex: 24.6%) et pour la Contribution à la Formation Professionnelle (CFP, ex: 0.2%).
    -   Une entrée de dépense est automatiquement créée dans la table `expenses` pour tracer cette cotisation.
    -   Le système surveille le dépassement d'un seuil de CA annuel (ex: 77 700 €) et alerte l'utilisateur si nécessaire.

-   **Génération de Rapports Financiers :**
    -   **Compte de résultat :** Calcule le revenu annuel (CA des factures payées), soustrait les cotisations sociales payées et les autres dépenses (`expenses`) pour déterminer le résultat net.
    -   **Bilan comptable :** Calcule l'actif (trésorerie, créances clients, immobilisations) et le passif (dettes sociales et fournisseurs) pour en déduire les capitaux propres.
    -   Ces rapports peuvent être exportés au format PDF.

-   **Exports Comptables :**
    -   Le système peut exporter un journal des écritures comptables (recettes et dépenses) d'une année donnée au format CSV, ce qui facilite la transmission à un comptable.

### 2.2. Gestion des E-mails (`email_manager.py`)

L'application intègre un client SMTP pour communiquer avec les patients.

-   **Configuration :**
    -   L'utilisateur peut configurer ses paramètres SMTP (serveur, port, identifiants, sécurité TLS) via une interface dédiée.
    -   Cette configuration est stockée dans la base de données (`email_config`). Une fonction de test permet de valider les paramètres.

-   **Envoi d'e-mails :**
    -   Le système peut envoyer des e-mails simples et avec pièces jointes.
    -   La fonctionnalité principale est l'envoi de **confirmations et de rappels de rendez-vous**.

-   **Modèles (Templates) :**
    -   L'e-mail de confirmation de rendez-vous est basé sur un modèle personnalisable par l'utilisateur.
    -   Des placeholders (ex: `{client_name}`, `{appointment_date}`) sont utilisés pour insérer dynamiquement les informations du rendez-vous.

-   **Journalisation (Logging) :**
    -   Chaque envoi d'e-mail lié à un rendez-vous est consigné dans la table `email_logs` avec son statut (succès/échec), ce qui permet de tracer les communications.

### 2.3. Gestion des Données Client (`database.py`, `directory_manager.py`)

La gestion des clients est une fonctionnalité fondamentale.

-   **CRUD (Create, Read, Update, Delete) :**
    -   L'application permet la gestion complète du cycle de vie d'un client.
    -   La suppression d'un client (`delete_client`) est une opération en cascade : elle supprime le client ainsi que toutes les données qui lui sont associées (séances, tests, factures, rendez-vous), garantissant l'intégrité des données.

-   **Archivage :**
    -   Les clients peuvent être archivés plutôt que supprimés, ce qui permet de les masquer de la liste active tout en conservant leur historique.

-   **Gestion des Fichiers :**
    -   Pour chaque client, un dossier est créé sur le système de fichiers (`data/clients/{nom_du_client}`).
    -   Ce dossier sert à stocker les documents exportés (notes, résultats de tests, factures en PDF).

### 2.4. Gestion des Tests Psychologiques (`test_manager.py`)

-   **Définition des tests :**
    -   Les tests sont définis dans des fichiers JSON (`data/tests_definitions`). Chaque fichier décrit les questions, les types de réponses (ex: QCM, échelle de Likert) et les règles de calcul des scores.
-   **Passation des tests :**
    -   L'interface de passation de test est générée dynamiquement à partir du fichier de définition.
-   **Traitement des résultats :**
    -   Après la passation, le `TestManager` traite les réponses, calcule les scores selon les règles définies et stocke le résultat complet (réponses + scores) au format JSON dans la table `tests`.

## 3. Interface Utilisateur (UI) et Workflows

L'application est structurée autour d'une fenêtre principale (`MainWindow`) avec une barre d'onglets qui donne accès aux différentes sections fonctionnelles.

### 3.1. Structure Générale (`ui_main_window.py`)

-   **Fenêtre Principale :** Contient quatre onglets principaux :
    1.  **Dossiers Clients (`ClientDashboard`)**
    2.  **Cabinet & Agenda (`CabinetDashboard`)**
    3.  **Finances (`FinancialDashboard`)**
    4.  **Livre des Recettes (`ModernRevenueBookWidget`)**
-   **Barre d'outils :** Propose des actions globales comme l'accès à la configuration, la sélection du thème et l'ouverture de la fenêtre de débogage.
-   **Orchestration :** La `MainWindow` initialise tous les managers (logique métier) et les passe aux dashboards correspondants. Elle connecte les signaux émis par les UI (ex: clic sur un bouton) aux fonctions des managers.

### 3.2. Workflow : Gestion d'un Client (`ui_client_dashboard.py`)

Cet onglet est le centre de la gestion des patients.

-   **Vue principale :** L'écran est divisé en deux :
    -   À gauche : une liste des clients (filtrable par actifs/archivés) et un historique des séances/tests du client sélectionné.
    -   À droite : les détails du client sélectionné, la liste de ses factures, ses objectifs thérapeutiques et son prochain rendez-vous.
-   **Workflow typique :**
    1.  L'utilisateur sélectionne un client dans la liste.
    2.  Toutes les informations du client sont chargées et affichées dans les différentes sections.
    3.  L'utilisateur peut alors effectuer diverses actions :
        -   **Ajouter une note de séance :** Ouvre un éditeur de notes basé sur un modèle.
        -   **Faire passer un test :** Lance l'interface de passation de test.
        -   **Attribuer une prestation :** Crée une nouvelle facture (`invoice`) pour le client.
        -   **Prendre un rendez-vous :** Ouvre un dialogue pour créer un `appointment`.
        -   **Changer le statut d'une facture :** Met à jour une facture (ex: passer à 'paid'). Si la facture est marquée comme payée, un dialogue s'ouvre pour enregistrer l'encaissement dans le `revenue_book`.

### 3.3. Workflow : Gestion du Cabinet et de l'Agenda (`ui_cabinet_dashboard.py`)

Cet onglet gère les paramètres globaux et l'agenda.

-   **Vue principale :**
    -   À gauche : des panneaux pour gérer les prestations, les informations du thérapeute, la configuration SMTP et les modèles de notes. On y trouve aussi un aperçu des événements à venir.
    -   À droite : l'agenda (`TimeGridAgenda`) qui affiche les rendez-vous et événements personnels sur une grille horaire, ainsi que des indicateurs (CA du mois).
-   **Workflow typique :**
    -   **Gestion des prestations :** L'utilisateur ajoute ou modifie les services qu'il propose. Ces services sont ensuite utilisés lors de la création de factures.
    -   **Gestion de l'agenda :** L'utilisateur visualise sa semaine, peut naviguer dans le temps, et créer des rendez-vous ou des événements personnels directement en cliquant sur la grille. La création d'un rendez-vous pour un client ouvre le même dialogue que depuis le `ClientDashboard`.

### 3.4. Workflow : Suivi Financier (`ui_financial_dashboard.py`)

Cet onglet est dédié à la comptabilité.

-   **Vue principale :** Organisée en onglets :
    -   **Bilan Comptable :** Affiche une vue d'ensemble en temps réel des revenus, dépenses et du résultat.
    -   **Dépenses :** Permet d'ajouter des dépenses professionnelles, en utilisant éventuellement des modèles de charges récurrentes.
    -   **URSSAF :** Affiche un tableau récapitulatif des cotisations calculées pour chaque trimestre de l'année sélectionnée, avec leur statut de paiement.
    -   **Rapports :** Permet de générer et d'exporter les documents comptables (journal, bilan, compte de résultat).
-   **Workflow typique :**
    -   L'utilisateur se rend dans l'onglet "Dépenses" pour enregistrer ses frais professionnels.
    -   À la fin d'un trimestre, il va dans l'onglet "URSSAF", sélectionne l'année et le trimestre, et le système calcule automatiquement le montant des cotisations dues. Il peut alors marquer la cotisation comme "payée".
    -   En fin d'année, il se rend dans l'onglet "Rapports" pour exporter les documents nécessaires à sa déclaration ou pour son comptable.

## 4. Dépendances et Intégrations Externes

### 4.1. Dépendances Logicielles

L'application s'appuie sur plusieurs bibliothèques Python tierces pour fonctionner. La migration nécessitera de trouver des équivalents dans le nouvel écosystème technologique ou de conserver une compatibilité.

-   **`PyQt5`**: (Cœur) La bibliothèque principale pour toute l'interface graphique (fenêtres, boutons, widgets, etc.).
-   **`matplotlib`**: (Cœur) Utilisée pour générer des graphiques et des visualisations de données, notamment dans le dashboard financier.
-   **`reportlab`**: (Cœur) Essentielle pour la génération de documents PDF (factures, rapports comptables, fiches client).
-   **`Jinja2`**: (Cœur) Moteur de templates, probablement utilisé pour générer des documents HTML ou des corps d'e-mails complexes (bien que l'usage principal semble être des `.format()` simples dans le code analysé).
-   **`cryptography`**: (Cœur) Utilisée pour chiffrer et déchiffrer certaines données sensibles dans la base de données (ex: mots de passe SMTP), via l'algorithme Fernet.
-   **`python-docx`**: (Cœur) Permet la création et la manipulation de documents Microsoft Word (.docx), utilisée pour exporter les notes de séance.
-   **`psutil`**: (Utilitaire) Permet de récupérer des informations sur le système (utilisation CPU, mémoire), probablement à des fins de débogage ou de monitoring.
-   **`pyinstaller`, `py2app`, `cx_Freeze`**: (Packaging) Outils utilisés pour empaqueter l'application Python en un exécutable autonome pour différentes plateformes (Windows, macOS).
-   **`openpyxl`, `xlsxwriter`**: (Optionnel) Bibliothèques pour la lecture et l'écriture de fichiers Excel (.xlsx), probablement pour des fonctionnalités d'import/export de données non explorées ici.

### 4.2. Intégrations avec le Système de Fichiers

L'application interagit directement avec le système de fichiers de l'utilisateur pour la persistance des données et les exports.

-   **Base de données :** Le fichier de base de données `theradb.db` est stocké à la racine du répertoire de l'application.
-   **Dossiers Clients (`directory_manager.py`) :**
    -   Un dossier principal `data/clients/` est créé.
    -   Pour chaque client ajouté, un sous-dossier portant son nom est créé (ex: `data/clients/John Doe/`).
    -   À l'intérieur du dossier de chaque client, des sous-dossiers thématiques sont créés pour organiser les fichiers exportés :
        -   `Factures/` (pour les PDF des factures)
        -   `Notes/` (pour les .docx des notes de séance)
        -   `Tests/` (pour les PDF des résultats de tests)
-   **Définitions de tests :** Les fichiers JSON qui définissent la structure des tests psychologiques sont lus depuis le dossier `data/tests_definitions/`.

## 5. Synthèse et Recommandations pour la Migration

Ce document a détaillé l'architecture et le fonctionnement de l'application Thérapeute V8.1.11. La migration vers une nouvelle plateforme technologique est un projet d'envergure qui nécessitera de réimplémenter l'ensemble des fonctionnalités décrites ci-dessus.

### 5.1. Synthèse de l'Architecture

-   **Type d'application :** Application de bureau monolithique.
-   **Stockage :** Base de données locale unique (SQLite), couplée à un stockage de fichiers sur le disque local pour les documents exportés.
-   **Logique :** La logique métier est principalement encapsulée dans des classes "manager" (ex: `FinancialManager`) qui opèrent sur la base de données.
-   **Interface Utilisateur :** L'UI est construite avec un framework de widgets de bureau (PyQt5) et suit un design classique à base d'onglets et de formulaires.

### 5.2. Points d'Attention pour la Migration

1.  **Modèle de Données :** Le schéma de la base de données est le cœur de l'application. Il est **essentiel de le recréer à l'identique** dans la nouvelle application pour garantir la conservation des fonctionnalités. Une migration des données existantes (depuis le format SQLite) devra être prévue.

2.  **Logique Métier :** La logique la plus complexe réside dans :
    -   Le `FinancialManager` : les calculs de cotisations et la génération de rapports devront être réimplémentés avec une grande attention.
    -   Le `DatabaseManager` : les opérations en cascade (comme `delete_client`) qui garantissent l'intégrité des données sont cruciales.

3.  **Interface Utilisateur :** L'UI est dense. La migration est l'occasion de repenser l'ergonomie, mais il faudra s'assurer que tous les workflows décrits dans la section 3 sont bien pris en charge. L'agenda avec sa grille horaire (`TimeGridAgenda`) est l'un des composants les plus complexes à réimplémenter.

4.  **Dépendances :** Pour chaque dépendance listée dans la section 4, il faudra trouver un équivalent mature dans la nouvelle technologie choisie. Une attention particulière doit être portée à `reportlab` (génération de PDF), qui est une fonctionnalité clé pour l'utilisateur.

### 5.3. Ordre de Migration Suggéré

Pour une migration incrémentale, l'ordre suivant pourrait être envisagé :

1.  **Fondations :** Mettre en place le nouveau projet, la base de données (avec le schéma documenté) et les outils de migration de données.
2.  **Gestion des Clients et du Cabinet :** Implémenter la gestion des clients et des informations du thérapeute. C'est le socle de l'application.
3.  **Agenda et Rendez-vous :** Développer le module d'agenda, la prise de rendez-vous et la gestion des événements personnels.
4.  **Facturation :** Implémenter la création de factures, la gestion des prestations et le livre des recettes.
5.  **Fonctionnalités Avancées :** Porter la gestion des notes de séance, des tests, la comptabilité (dépenses, URSSAF) et les exports.
6.  **Intégrations :** Finaliser l'intégration de l'envoi d'e-mails.

Ce document constitue une base solide pour lancer le développement de la nouvelle version de l'application sur une plateforme indépendante de Python.