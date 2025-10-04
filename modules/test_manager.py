# Fichier : modules/test_manager.py
import os
import json
from collections import defaultdict
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class TestManager:
    def __init__(self, tests_dir="data/tests_definitions"):
        self.tests_dir = tests_dir
        self.available_tests = self._discover_tests()

    def _discover_tests(self):
        tests = {}
        if not os.path.exists(self.tests_dir):
            logging.warning(f"Le dossier des tests '{self.tests_dir}' n'existe pas.")
            return tests
            
        for filename in os.listdir(self.tests_dir):
            if filename.endswith(".json"):
                try:
                    with open(os.path.join(self.tests_dir, filename), 'r', encoding='utf-8') as f:
                        test_data = json.load(f)
                        if 'test_id' in test_data and 'test_name' in test_data:
                            tests[test_data['test_id']] = test_data
                except (json.JSONDecodeError, IOError) as e:
                    logging.error(f"Erreur chargement test {filename}: {e}")
        return tests

    def get_available_tests(self):
        return {tid: {'name': t['test_name'], 'description': t.get('description', '')} for tid, t in self.available_tests.items()}

    def get_test_definition(self, test_id):
        return self.available_tests.get(test_id)

    def process_results(self, test_id, responses):
        test_def = self.get_test_definition(test_id)
        if not test_def:
            logging.error(f"Test {test_id} non trouvé.")
            return {"type": "error", "message": "Test non trouvé"}

        test_type = test_def.get("test_type", "")
        processed_results = {"type": "unknown", "summary": {}, "raw": responses}

        if test_type.startswith("scored_questionnaire"):
            scores = defaultdict(float)
            for resp in responses:
                question = next((q for q in test_def['questions'] if q['question_id'] == resp['question_id']), None)
                if question and 'score_impact' in question:
                    category = question['score_impact']['category']
                    scores[category] += resp['answer']
            
            counts = defaultdict(int)
            for q in test_def['questions']:
                if 'score_impact' in q:
                    counts[q['score_impact']['category']] += 1
            
            final_scores = {cat: (total / counts[cat]) if counts[cat] > 0 else 0 for cat, total in scores.items()}
            
            processed_results["type"] = "quantitative"
            processed_results["summary"] = final_scores
        
        elif test_type == "typology" or test_type == "typology_forced_choice":
            scores = defaultdict(int)
            if test_def.get("result_metadata", {}).get("scales"):
                 for resp in responses:
                    question = next((q for q in test_def['questions'] if q['question_id'] == resp['question_id']), None)
                    option = next((opt for opt in question['options'] if opt['option_id'] == resp['answer']), None)
                    if option and 'score_impact' in option:
                        scores[option['score_impact']['category']] += option['score_impact']['points']
                 processed_results["type"] = "quantitative"
                 processed_results["summary"] = dict(scores)

            elif test_def.get("result_metadata", {}).get("dichotomies"):
                for resp in responses:
                    question = next((q for q in test_def['questions'] if q['question_id'] == resp['question_id']), None)
                    option = next((opt for opt in question['options'] if opt['option_id'] == resp['answer']), None)
                    if option and 'score_impact' in option:
                        scores[option['score_impact']['pole']] += 1

                final_type = ""
                for dichotomy in test_def['result_metadata']['dichotomies']:
                    pole1_id, pole2_id = list(dichotomy['poles'].keys())
                    final_type += pole1_id if scores.get(pole1_id, 0) >= scores.get(pole2_id, 0) else pole2_id

                processed_results["type"] = "typology"
                processed_results["summary"] = {"type": final_type, "description": "Description détaillée du type à ajouter."}

        elif test_type.startswith("qualitative"):
            qualitative_responses = []
            for resp in responses:
                question = next((q for q in test_def['questions'] if q['question_id'] == resp['question_id']), None)
                if question:
                    qualitative_responses.append({"question": question['text'], "answer": resp['answer']})
            processed_results["type"] = "qualitative"
            processed_results["responses"] = qualitative_responses

        return processed_results