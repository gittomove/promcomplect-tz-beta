import re
import camelot
import pandas as pd
from sentence_transformers import SentenceTransformer, util
from difflib import SequenceMatcher
from fuzzywuzzy import fuzz
import numpy as np

class ImprovedColumnMapper:
    def __init__(self, standard_cols):
        self.model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        self.standard_cols = standard_cols
        self.standard_embs = self.model.encode(standard_cols, convert_to_tensor=True)
        
        # Создаем словари ключевых слов для каждой стандартной колонки
        self.keywords_map = {
            "№": ["номер", "№", "п/п", "пп", "num", "number", "n"],
            "Наименование": ["наименование", "название", "товар", "продукт", "наим", "name"],
            "Характеристики": ["характеристики", "описание", "спецификация", "свойства", "характ", "spec"],
            "Единица измерения": ["единица", "измерения", "ед", "изм", "unit", "мера", "размерность"],
            "Количество": ["количество", "кол-во", "кол", "штук", "qty", "amount", "объем"],
            "Место поставки": ["место", "поставки", "адрес", "доставка", "location", "delivery"],
            "Срок поставки": ["срок", "поставки", "время", "дата", "период", "deadline", "term"],
            "Гарантия": ["гарантия", "warranty", "гарант", "обслуживание"],
            "Код ОКПД-2": ["окпд", "код", "классификация", "okpd", "кодировка"]
        }
        
        # Создаем обратный индекс: ключевое слово -> стандартная колонка
        self.keyword_to_col = {}
        for col, keywords in self.keywords_map.items():
            for keyword in keywords:
                self.keyword_to_col[keyword.lower()] = col

    def normalize_text(self, text):
        """Нормализация текста: убираем лишние символы, приводим к нижнему регистру"""
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def keyword_match(self, col_name):
        """Поиск по ключевым словам"""
        normalized = self.normalize_text(col_name)
        words = normalized.split()
        
        # Ищем прямые совпадения
        for word in words:
            if word in self.keyword_to_col:
                return self.keyword_to_col[word], 1.0
        
        # Ищем частичные совпадения
        best_match = None
        best_score = 0
        
        for keyword, standard_col in self.keyword_to_col.items():
            for word in words:
                if keyword in word or word in keyword:
                    score = len(keyword) / max(len(keyword), len(word))
                    if score > best_score:
                        best_score = score
                        best_match = standard_col
        
        return best_match, best_score

    def fuzzy_match(self, col_name):
        """Нечеткое сравнение строк"""
        best_match = None
        best_score = 0
        
        for standard_col in self.standard_cols:
            # Используем разные алгоритмы fuzzy matching
            ratio = fuzz.ratio(col_name.lower(), standard_col.lower())
            partial_ratio = fuzz.partial_ratio(col_name.lower(), standard_col.lower())
            token_sort = fuzz.token_sort_ratio(col_name.lower(), standard_col.lower())
            
            # Берем максимальный скор
            score = max(ratio, partial_ratio, token_sort) / 100.0
            
            if score > best_score:
                best_score = score
                best_match = standard_col
        
        return best_match, best_score

    def semantic_match(self, col_name):
        """Семантическое сравнение"""
        col_emb = self.model.encode([col_name], convert_to_tensor=True)
        scores = util.cos_sim(col_emb, self.standard_embs)[0]
        best_idx = scores.argmax().item()
        best_score = scores[best_idx].item()
        return self.standard_cols[best_idx], best_score

    def map_columns_batch(self, col_names: list, min_confidence=0.3) -> dict:
        """Маппинг всех колонок сразу с предотвращением дублирования"""
        used_standard_cols = set()
        mapping_results = {}
        
        # Сначала собираем все кандидаты для каждой колонки
        all_candidates = {}
        for col_name in col_names:
            if not col_name or not col_name.strip():
                all_candidates[col_name] = [(self.standard_cols[0], 0.5, "default")]
                continue
                
            candidates = []
            
            # 1. Ключевые слова
            keyword_match, keyword_score = self.keyword_match(col_name)
            if keyword_match:
                candidates.append((keyword_match, keyword_score * 1.5, "keyword"))
            
            # 2. Fuzzy matching
            fuzzy_match, fuzzy_score = self.fuzzy_match(col_name)
            if fuzzy_match:
                candidates.append((fuzzy_match, fuzzy_score * 1.2, "fuzzy"))
            
            # 3. Семантическое сравнение
            semantic_match, semantic_score = self.semantic_match(col_name)
            if semantic_match:
                candidates.append((semantic_match, semantic_score * 1.0, "semantic"))
            
            # Сортируем по убыванию score
            candidates.sort(key=lambda x: x[1], reverse=True)
            all_candidates[col_name] = candidates if candidates else [(self.standard_cols[0], 0.1, "fallback")]
        
        # Теперь назначаем маппинг, избегая дублирования
        # Сначала обрабатываем колонки с наивысшими score
        col_best_scores = {}
        for col_name, candidates in all_candidates.items():
            if candidates:
                col_best_scores[col_name] = candidates[0][1]
        
        # Сортируем колонки по убыванию их лучшего score
        sorted_cols = sorted(col_best_scores.items(), key=lambda x: x[1], reverse=True)
        
        for col_name, _ in sorted_cols:
            candidates = all_candidates[col_name]
            
            # Ищем первый доступный кандидат
            assigned = False
            for standard_col, score, method in candidates:
                if standard_col not in used_standard_cols and score >= min_confidence:
                    mapping_results[col_name] = standard_col
                    used_standard_cols.add(standard_col)
                    print(f"Mapped '{col_name}' -> '{standard_col}' via {method} (confidence: {score:.3f})")
                    assigned = True
                    break
            
            # Если ничего не нашли, назначаем первую доступную стандартную колонку
            if not assigned:
                for standard_col in self.standard_cols:
                    if standard_col not in used_standard_cols:
                        mapping_results[col_name] = standard_col
                        used_standard_cols.add(standard_col)
                        print(f"Fallback: '{col_name}' -> '{standard_col}' (no good match)")
                        break
        
        return mapping_results

    def map_column(self, col_name: str, min_confidence=0.3) -> str:
        """Backward compatibility - одиночный маппинг"""
        result = self.map_columns_batch([col_name], min_confidence)
        return result.get(col_name, self.standard_cols[0])
