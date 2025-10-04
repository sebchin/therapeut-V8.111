# Fichier : modules/ui_test_widgets.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
                             QStackedWidget, QRadioButton, QTextEdit, QSlider,
                             QGroupBox, QScrollArea, QMessageBox, QWidget, QListWidget, 
                             QListWidgetItem, QDialogButtonBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import io
import base64

class TestSelectionDialog(QDialog):
    def __init__(self, available_tests, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sélectionner un Test")
        self.setMinimumSize(500, 400)
        
        layout = QVBoxLayout(self)
        
        # Titre
        title_label = QLabel("Choisissez le test à faire passer au client :")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(title_label)
        
        # Liste des tests
        self.test_list = QListWidget()
        self.test_list.setAlternatingRowColors(True)
        
        for test_id, test_info in available_tests.items():
            item = QListWidgetItem()
            item.setText(f"{test_info['name']}")
            if test_info.get('description'):
                item.setToolTip(test_info['description'])
            item.setData(Qt.UserRole, test_id)
            self.test_list.addItem(item)
        
        layout.addWidget(self.test_list)
        
        # Boutons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        # Sélectionner le premier test par défaut
        if self.test_list.count() > 0:
            self.test_list.setCurrentRow(0)
    
    def get_selected_test_id(self):
        current_item = self.test_list.currentItem()
        if current_item:
            return current_item.data(Qt.UserRole)
        return None

class TestRunnerDialog(QDialog):
    def __init__(self, test_definition, parent=None):
        super().__init__(parent)
        self.test_def = test_definition
        self.current_question_index = 0
        self.responses = []

        self.setWindowTitle(self.test_def['test_name'])
        self.setMinimumSize(600, 400)

        main_layout = QVBoxLayout(self)
        self.instructions_label = QLabel(self.test_def['instructions'])
        self.instructions_label.setWordWrap(True)
        
        self.question_container = QStackedWidget()

        self.next_button = QPushButton("Suivant")
        self.next_button.clicked.connect(self.next_question)

        main_layout.addWidget(self.instructions_label)
        main_layout.addWidget(self.question_container, 1)
        main_layout.addWidget(self.next_button, 0, Qt.AlignRight)

        self.load_questions()
        self.show_question()

    def load_questions(self):
        for q_def in self.test_def['questions']:
            widget = self.create_question_widget(q_def)
            self.question_container.addWidget(widget)

    def create_question_widget(self, q_def):
        container = QWidget()
        layout = QVBoxLayout(container)
        label = QLabel(q_def['text'])
        label.setWordWrap(True)
        label.setFont(QFont("Arial", 14))
        layout.addWidget(label)
        
        response_widget = None
        q_type = q_def['question_type']
        
        if q_type == 'slider':
            response_widget = QSlider(Qt.Horizontal)
            response_widget.setRange(0, 24)
            response_widget.setValue(12)
        elif q_type == 'open_ended_text':
            response_widget = QTextEdit()
        elif q_type == 'multiple_choice_single':
            response_widget = QWidget()
            radio_layout = QVBoxLayout(response_widget)
            for opt in q_def['options']:
                radio = QRadioButton(opt['text'])
                radio.setProperty("option_id", opt['option_id'])
                radio_layout.addWidget(radio)
        elif q_type == 'likert_scale':
            response_widget = QWidget()
            radio_layout = QHBoxLayout(response_widget)
            labels = ["Pas du tout", "Plutôt non", "Plutôt oui", "Tout à fait"]
            for i, label_text in enumerate(labels):
                radio = QRadioButton(label_text)
                radio.setProperty("score", i)
                radio_layout.addWidget(radio)

        if response_widget:
            container.setProperty("response_widget", response_widget)
            layout.addWidget(response_widget)
            
        return container

    def show_question(self):
        if self.current_question_index < self.question_container.count():
            self.question_container.setCurrentIndex(self.current_question_index)
            if self.current_question_index == self.question_container.count() - 1:
                self.next_button.setText("Terminer")
        else:
            self.accept()

    def next_question(self):
        if not self.collect_response():
            QMessageBox.warning(self, "Réponse requise", "Veuillez sélectionner une réponse avant de continuer.")
            return
        self.current_question_index += 1
        self.show_question()

    def collect_response(self):
        current_widget = self.question_container.currentWidget()
        q_def = self.test_def['questions'][self.current_question_index]
        response_widget = current_widget.property("response_widget")
        answer = None
        
        q_type = q_def['question_type']
        if q_type == 'slider':
            answer = response_widget.value() / 4.0
        elif q_type == 'open_ended_text':
            answer = response_widget.toPlainText()
        elif q_type == 'multiple_choice_single':
            for radio in response_widget.findChildren(QRadioButton):
                if radio.isChecked():
                    answer = radio.property("option_id")
                    break
        elif q_type == 'likert_scale':
            for radio in response_widget.findChildren(QRadioButton):
                if radio.isChecked():
                    answer = radio.property("score")
                    break
        
        if answer is None and q_type in ['multiple_choice_single', 'likert_scale']:
            return False # Indique qu'aucune réponse n'a été collectée

        self.responses.append({"question_id": q_def['question_id'], "answer": answer})
        return True

    def get_responses(self):
        return self.responses

class ResultsDialog(QDialog):
    def __init__(self, client_name, test_data, processed_results, parent=None):
        super().__init__(parent)
        self.client_name = client_name
        self.test_data = test_data
        self.processed_results = processed_results
        
        self.setWindowTitle(f"Résultats du {test_data['test_name']}")
        self.setMinimumSize(800, 600)
        
        main_layout = QVBoxLayout(self)
        header_label = QLabel(f"<b>{test_data['test_name']}</b> pour <b>{client_name}</b>")
        header_label.setFont(QFont("Arial", 16))
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        container = QWidget()
        self.results_layout = QVBoxLayout(container)
        self.scroll_area.setWidget(container)

        self.export_html_button = QPushButton("Exporter en HTML")
        
        main_layout.addWidget(header_label)
        main_layout.addWidget(self.scroll_area, 1)
        main_layout.addWidget(self.export_html_button, 0, Qt.AlignRight)

        self.display_results()

    def display_results(self):
        results_type = self.processed_results.get('type')
        if results_type == 'quantitative':
            self.display_quantitative_results()
        elif results_type == 'qualitative':
            self.display_qualitative_results()
        elif results_type == 'typology':
            self.display_typology_results()

    def display_quantitative_results(self):
        scores = self.processed_results.get('summary', {})
        fig, ax = plt.subplots(figsize=(10, len(scores) * 0.5))
        ax.barh(list(scores.keys()), list(scores.values()))
        fig.tight_layout()
        canvas = FigureCanvas(fig)
        self.results_layout.addWidget(canvas)

    def display_qualitative_results(self):
        responses = self.processed_results.get('responses', [])
        for resp in responses:
            group = QGroupBox(resp['question'])
            layout = QVBoxLayout(group)
            label = QLabel(resp['answer'])
            label.setWordWrap(True)
            layout.addWidget(label)
            self.results_layout.addWidget(group)

    def display_typology_results(self):
        summary = self.processed_results.get('summary', {})
        label = QLabel(f"<h2>Profil : {summary.get('type', 'N/A')}</h2><p>{summary.get('description', '')}</p>")
        label.setWordWrap(True)
        self.results_layout.addWidget(label)

    def get_charts_as_base64(self):
        charts = {}
        if self.processed_results.get('type') == 'quantitative':
            scores = self.processed_results.get('summary', {})
            fig, ax = plt.subplots(figsize=(8, 6))
            ax.barh(list(scores.keys()), list(scores.values()))
            ax.set_title("Scores par Catégorie")
            fig.tight_layout()
            
            buf = io.BytesIO()
            fig.savefig(buf, format='png')
            buf.seek(0)
            charts["Scores Détaillés"] = base64.b64encode(buf.read()).decode('utf-8')
            plt.close(fig)
        return charts