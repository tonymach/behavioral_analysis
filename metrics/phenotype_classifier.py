"""
Phenotype Classification Module.
Identifies behavioral phenotypes and predicts clinical outcomes.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import warnings
warnings.filterwarnings('ignore')

from config.constants import (
    FREQUENT_CHECKER_THRESHOLD,
    RARE_CHECKER_THRESHOLD,
    HIGH_PERFORMER_THRESHOLD,
    LOW_PERFORMER_THRESHOLD
)


@dataclass
class PhenotypeProfile:
    """Complete phenotype profile for a participant."""
    primary_type: str
    confidence_score: float
    feature_vector: np.ndarray
    cluster_assignment: Optional[int]
    distance_to_centroid: Optional[float]
    percentile_ranks: Dict[str, float]
    prediction_features: Dict[str, float]
    clinical_indicators: Dict[str, Any]


class PhenotypeClassifier:
    """
    Advanced phenotype classification using multiple methods.
    Combines rule-based, clustering, and predictive approaches.
    """

    # Define phenotype categories
    PHENOTYPES = {
        'cautious_checker': {
            'description': 'Frequent menu checking with high accuracy',
            'key_features': ['high_menu_check_rate', 'high_accuracy', 'low_errors'],
            'clinical_relevance': 'May indicate anxiety or perfectionism'
        },
        'confident_performer': {
            'description': 'Rare menu checking with fast execution',
            'key_features': ['low_menu_check_rate', 'high_speed', 'moderate_accuracy'],
            'clinical_relevance': 'Good executive function and confidence'
        },
        'error_driven_checker': {
            'description': 'Reactive checking after errors',
            'key_features': ['error_correlated_checking', 'variable_performance'],
            'clinical_relevance': 'Learning-based adaptation strategy'
        },
        'spatial_explorer': {
            'description': 'High physical movement as memory aid',
            'key_features': ['high_movement', 'spatial_strategies', 'embodied_cognition'],
            'clinical_relevance': 'Uses spatial-motor system for cognitive support'
        },
        'methodical_processor': {
            'description': 'Systematic, consistent approach',
            'key_features': ['consistent_patterns', 'moderate_speed', 'low_variance'],
            'clinical_relevance': 'Strong procedural memory and planning'
        },
        'adaptive_learner': {
            'description': 'Shows clear improvement over time',
            'key_features': ['positive_learning_slope', 'strategy_evolution'],
            'clinical_relevance': 'High neuroplasticity and learning potential'
        }
    }

    def __init__(self):
        """Initialize phenotype classifier."""
        self.scaler = StandardScaler()
        self.pca = PCA(n_components=3)
        self.kmeans = None
        self.feature_names = []
        self.cluster_centroids = None

    def classify_participant(self, behavioral_signature: Dict,
                            session_history: Optional[List[Dict]] = None) -> PhenotypeProfile:
        """
        Classify a participant's phenotype using multi-method approach.

        Args:
            behavioral_signature: Complete behavioral signature
            session_history: Optional longitudinal data

        Returns:
            PhenotypeProfile with classification results
        """
        # Extract features
        features = self._extract_features(behavioral_signature, session_history)

        # Rule-based classification
        rule_based_type, rule_confidence = self._rule_based_classification(features)

        # Clustering-based classification (if we have a trained model)
        cluster_type, cluster_confidence, cluster_id, distance = self._cluster_based_classification(features)

        # Combine classifications
        if rule_confidence > cluster_confidence:
            primary_type = rule_based_type
            confidence = rule_confidence
        else:
            primary_type = cluster_type
            confidence = cluster_confidence

        # Calculate percentile ranks
        percentile_ranks = self._calculate_percentile_ranks(features)

        # Extract prediction features
        prediction_features = self._extract_prediction_features(features, session_history)

        # Identify clinical indicators
        clinical_indicators = self._identify_clinical_indicators(features, primary_type)

        return PhenotypeProfile(
            primary_type=primary_type,
            confidence_score=confidence,
            feature_vector=np.array(list(features.values())),
            cluster_assignment=cluster_id,
            distance_to_centroid=distance,
            percentile_ranks=percentile_ranks,
            prediction_features=prediction_features,
            clinical_indicators=clinical_indicators
        )

    def train_clustering_model(self, participant_signatures: List[Dict]) -> None:
        """
        Train clustering model on multiple participants.

        Args:
            participant_signatures: List of behavioral signatures
        """
        if len(participant_signatures) < 3:
            print("Need at least 3 participants for clustering")
            return

        # Extract features for all participants
        feature_matrix = []
        for signature in participant_signatures:
            features = self._extract_features(signature)
            feature_matrix.append(list(features.values()))

        feature_matrix = np.array(feature_matrix)

        # Standardize features
        feature_matrix_scaled = self.scaler.fit_transform(feature_matrix)

        # Apply PCA for dimensionality reduction
        feature_matrix_pca = self.pca.fit_transform(feature_matrix_scaled)

        # Determine optimal number of clusters
        n_clusters = min(6, len(participant_signatures) // 2)

        # Train KMeans
        self.kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        self.kmeans.fit(feature_matrix_pca)

        # Store centroids
        self.cluster_centroids = self.kmeans.cluster_centers_

        print(f"Trained clustering model with {n_clusters} clusters")

    def _extract_features(self, behavioral_signature: Dict,
                         session_history: Optional[List[Dict]] = None) -> Dict[str, float]:
        """Extract classification features from behavioral data."""
        features = {}

        # Cognitive features
        if 'cognitive' in behavioral_signature:
            cog = behavioral_signature['cognitive']
            features['menu_check_rate'] = cog.get('menu_check_rate', 0)
            features['memory_span'] = cog.get('memory_span', 0)
            features['cognitive_flexibility'] = cog.get('cognitive_flexibility', 0)
            features['error_recovery_time'] = cog.get('error_recovery_time', 0)
            features['working_memory_load'] = cog.get('working_memory_load', 0)

        # Spatial features
        if 'spatial' in behavioral_signature:
            spatial = behavioral_signature['spatial']
            features['movement_range'] = spatial.get('movement_range', 0)
            features['path_complexity'] = spatial.get('path_complexity', 0)
            features['space_utilization'] = spatial.get('space_utilization', 0)
            features['exploration_rate'] = spatial.get('exploration_rate', 0)

        # Visual features
        if 'visual' in behavioral_signature:
            visual = behavioral_signature['visual']
            features['gaze_efficiency'] = visual.get('gaze_efficiency', 0)
            features['attention_distribution'] = visual.get('attention_distribution', 0)
            features['fixation_stability'] = visual.get('fixation_stability', 0)

        # Motor features
        if 'motor' in behavioral_signature:
            motor = behavioral_signature['motor']
            features['movement_smoothness'] = motor.get('movement_smoothness', 0)
            features['targeting_accuracy'] = motor.get('targeting_accuracy', 0)
            features['movement_stability'] = motor.get('movement_stability', 0)
            features['reaction_speed'] = motor.get('reaction_speed', 0)

        # Learning features from session history
        if session_history and len(session_history) > 1:
            features['learning_rate'] = self._calculate_learning_rate(session_history)
            features['consistency'] = self._calculate_consistency(session_history)
            features['improvement'] = self._calculate_improvement(session_history)
        else:
            features['learning_rate'] = 0
            features['consistency'] = 0.5
            features['improvement'] = 0

        self.feature_names = list(features.keys())
        return features

    def _rule_based_classification(self, features: Dict[str, float]) -> Tuple[str, float]:
        """Apply rule-based classification logic."""
        scores = {}

        # Cautious Checker
        cautious_score = 0
        if features.get('menu_check_rate', 0) > 5:  # >5 checks/min
            cautious_score += 0.4
        if features.get('targeting_accuracy', 0) > HIGH_PERFORMER_THRESHOLD:
            cautious_score += 0.3
        if features.get('error_recovery_time', 0) < 2:
            cautious_score += 0.3
        scores['cautious_checker'] = cautious_score

        # Confident Performer
        confident_score = 0
        if features.get('menu_check_rate', 0) < 2:  # <2 checks/min
            confident_score += 0.4
        if features.get('reaction_speed', 0) > 0.7:
            confident_score += 0.3
        if features.get('movement_smoothness', 0) > 0.7:
            confident_score += 0.3
        scores['confident_performer'] = confident_score

        # Error-Driven Checker
        error_driven_score = 0
        if features.get('error_recovery_time', 0) > 3:
            error_driven_score += 0.4
        if features.get('consistency', 0.5) < 0.4:
            error_driven_score += 0.3
        if 2 < features.get('menu_check_rate', 0) < 5:
            error_driven_score += 0.3
        scores['error_driven_checker'] = error_driven_score

        # Spatial Explorer
        spatial_score = 0
        if features.get('movement_range', 0) > 1.0:
            spatial_score += 0.4
        if features.get('exploration_rate', 0) > 0.6:
            spatial_score += 0.3
        if features.get('path_complexity', 0) > 2.0:
            spatial_score += 0.3
        scores['spatial_explorer'] = spatial_score

        # Methodical Processor
        methodical_score = 0
        if features.get('consistency', 0.5) > 0.7:
            methodical_score += 0.4
        if 0.4 < features.get('reaction_speed', 0) < 0.7:
            methodical_score += 0.3
        if features.get('cognitive_flexibility', 0) < 0.3:
            methodical_score += 0.3
        scores['methodical_processor'] = methodical_score

        # Adaptive Learner
        adaptive_score = 0
        if features.get('learning_rate', 0) > 0.1:
            adaptive_score += 0.4
        if features.get('improvement', 0) > 0.2:
            adaptive_score += 0.3
        if features.get('cognitive_flexibility', 0) > 0.6:
            adaptive_score += 0.3
        scores['adaptive_learner'] = adaptive_score

        # Find best match
        if scores:
            best_type = max(scores, key=scores.get)
            confidence = scores[best_type]
        else:
            best_type = 'cautious_checker'  # Default
            confidence = 0.3

        return best_type, confidence

    def _cluster_based_classification(self, features: Dict[str, float]) -> Tuple[str, float, Optional[int], Optional[float]]:
        """Apply clustering-based classification."""
        if self.kmeans is None:
            return 'unknown', 0.0, None, None

        # Prepare feature vector
        feature_vector = np.array([features.get(name, 0) for name in self.feature_names])
        feature_vector_scaled = self.scaler.transform(feature_vector.reshape(1, -1))
        feature_vector_pca = self.pca.transform(feature_vector_scaled)

        # Predict cluster
        cluster_id = self.kmeans.predict(feature_vector_pca)[0]

        # Calculate distance to centroid
        centroid = self.cluster_centroids[cluster_id]
        distance = np.linalg.norm(feature_vector_pca[0] - centroid)

        # Map cluster to phenotype (simplified mapping)
        cluster_to_phenotype = {
            0: 'cautious_checker',
            1: 'confident_performer',
            2: 'error_driven_checker',
            3: 'spatial_explorer',
            4: 'methodical_processor',
            5: 'adaptive_learner'
        }

        phenotype = cluster_to_phenotype.get(cluster_id % 6, 'unknown')

        # Confidence based on distance (closer = more confident)
        max_distance = 2.0  # Approximate max distance
        confidence = max(0, 1 - distance / max_distance)

        return phenotype, confidence, cluster_id, distance

    def _calculate_percentile_ranks(self, features: Dict[str, float]) -> Dict[str, float]:
        """Calculate percentile ranks for each feature."""
        percentiles = {}

        # Define expected ranges for each feature
        feature_ranges = {
            'menu_check_rate': (0, 10),
            'memory_span': (1, 6),
            'targeting_accuracy': (0, 1),
            'movement_range': (0, 5),
            'reaction_speed': (0, 1),
            'learning_rate': (-0.1, 0.3)
        }

        for feature, value in features.items():
            if feature in feature_ranges:
                min_val, max_val = feature_ranges[feature]
                percentile = (value - min_val) / (max_val - min_val)
                percentiles[feature] = np.clip(percentile, 0, 1)

        return percentiles

    def _extract_prediction_features(self, features: Dict[str, float],
                                    session_history: Optional[List[Dict]]) -> Dict[str, float]:
        """Extract features specifically for clinical prediction."""
        prediction_features = {}

        # Early session indicators (sessions 1-2)
        if session_history and len(session_history) >= 2:
            early_sessions = session_history[:2]
            prediction_features['early_accuracy'] = np.mean([
                s.get('success_rate', 0) for s in early_sessions
            ])
            prediction_features['early_memory_span'] = np.mean([
                s.get('memory_span', 0) for s in early_sessions
            ])
        else:
            prediction_features['early_accuracy'] = features.get('targeting_accuracy', 0.5)
            prediction_features['early_memory_span'] = features.get('memory_span', 3)

        # Composite predictors
        prediction_features['cognitive_reserve'] = (
            features.get('memory_span', 3) / 6 * 0.5 +
            features.get('cognitive_flexibility', 0.5) * 0.5
        )

        prediction_features['motor_integrity'] = (
            features.get('movement_smoothness', 0.5) * 0.3 +
            features.get('movement_stability', 0.5) * 0.3 +
            features.get('targeting_accuracy', 0.5) * 0.4
        )

        prediction_features['learning_capacity'] = (
            features.get('learning_rate', 0) * 0.5 +
            features.get('improvement', 0) * 0.3 +
            features.get('cognitive_flexibility', 0.5) * 0.2
        )

        return prediction_features

    def _identify_clinical_indicators(self, features: Dict[str, float],
                                     phenotype: str) -> Dict[str, Any]:
        """Identify clinically relevant indicators."""
        indicators = {
            'risk_factors': [],
            'protective_factors': [],
            'intervention_targets': [],
            'prognosis_indicators': []
        }

        # Risk factors
        if features.get('working_memory_load', 0) > 0.7:
            indicators['risk_factors'].append('high_cognitive_load')
        if features.get('error_recovery_time', 0) > 5:
            indicators['risk_factors'].append('slow_error_recovery')
        if features.get('consistency', 0.5) < 0.3:
            indicators['risk_factors'].append('high_variability')
        if features.get('movement_stability', 0.5) < 0.3:
            indicators['risk_factors'].append('motor_instability')

        # Protective factors
        if features.get('learning_rate', 0) > 0.1:
            indicators['protective_factors'].append('positive_learning_trajectory')
        if features.get('cognitive_flexibility', 0) > 0.6:
            indicators['protective_factors'].append('high_adaptability')
        if features.get('targeting_accuracy', 0) > 0.8:
            indicators['protective_factors'].append('preserved_motor_precision')
        if features.get('memory_span', 0) > 4:
            indicators['protective_factors'].append('strong_working_memory')

        # Intervention targets based on phenotype
        if phenotype == 'cautious_checker':
            indicators['intervention_targets'].extend([
                'confidence_building',
                'error_tolerance_training'
            ])
        elif phenotype == 'error_driven_checker':
            indicators['intervention_targets'].extend([
                'proactive_strategy_training',
                'error_prevention_focus'
            ])
        elif phenotype == 'spatial_explorer':
            indicators['intervention_targets'].extend([
                'path_optimization_training',
                'spatial_memory_exercises'
            ])

        # Prognosis indicators
        if features.get('learning_rate', 0) > 0.15:
            indicators['prognosis_indicators'].append('excellent_learning_potential')
        elif features.get('learning_rate', 0) > 0.05:
            indicators['prognosis_indicators'].append('good_learning_potential')
        else:
            indicators['prognosis_indicators'].append('limited_learning_potential')

        if features.get('consistency', 0.5) > 0.7:
            indicators['prognosis_indicators'].append('stable_performance')

        return indicators

    def _calculate_learning_rate(self, session_history: List[Dict]) -> float:
        """Calculate learning rate from session history."""
        if len(session_history) < 2:
            return 0

        success_rates = [s.get('success_rate', 0) for s in session_history]
        if not success_rates:
            return 0

        # Fit linear trend
        x = np.arange(len(success_rates))
        z = np.polyfit(x, success_rates, 1)

        return z[0]  # Slope

    def _calculate_consistency(self, session_history: List[Dict]) -> float:
        """Calculate performance consistency across sessions."""
        if len(session_history) < 2:
            return 0.5

        success_rates = [s.get('success_rate', 0) for s in session_history]
        if not success_rates:
            return 0.5

        # Calculate coefficient of variation (inverse for consistency)
        mean_rate = np.mean(success_rates)
        if mean_rate == 0:
            return 0

        cv = np.std(success_rates) / mean_rate
        consistency = 1 / (1 + cv)

        return consistency

    def _calculate_improvement(self, session_history: List[Dict]) -> float:
        """Calculate total improvement from first to last session."""
        if len(session_history) < 2:
            return 0

        first_rate = session_history[0].get('success_rate', 0)
        last_rate = session_history[-1].get('success_rate', 0)

        return last_rate - first_rate

    def predict_clinical_outcome(self, phenotype_profile: PhenotypeProfile) -> Dict[str, Any]:
        """
        Predict clinical outcomes based on phenotype profile.

        Args:
            phenotype_profile: Complete phenotype profile

        Returns:
            Dictionary with outcome predictions
        """
        predictions = {
            'recovery_likelihood': 0.5,
            'optimal_intervention': 'standard',
            'expected_improvement': 0.2,
            'time_to_plateau': 8,  # sessions
            'confidence': 0.5
        }

        # Recovery likelihood based on phenotype and features
        if phenotype_profile.primary_type == 'adaptive_learner':
            predictions['recovery_likelihood'] = 0.8
            predictions['expected_improvement'] = 0.4
        elif phenotype_profile.primary_type == 'confident_performer':
            predictions['recovery_likelihood'] = 0.7
            predictions['expected_improvement'] = 0.3
        elif phenotype_profile.primary_type == 'methodical_processor':
            predictions['recovery_likelihood'] = 0.65
            predictions['expected_improvement'] = 0.25

        # Adjust based on prediction features
        pred_features = phenotype_profile.prediction_features
        if pred_features.get('cognitive_reserve', 0) > 0.7:
            predictions['recovery_likelihood'] += 0.1
        if pred_features.get('learning_capacity', 0) > 0.6:
            predictions['expected_improvement'] += 0.1
            predictions['time_to_plateau'] -= 2

        # Determine optimal intervention
        if phenotype_profile.primary_type in ['cautious_checker', 'error_driven_checker']:
            predictions['optimal_intervention'] = 'confidence_building'
        elif phenotype_profile.primary_type == 'spatial_explorer':
            predictions['optimal_intervention'] = 'spatial_optimization'
        elif phenotype_profile.primary_type == 'adaptive_learner':
            predictions['optimal_intervention'] = 'accelerated_progression'

        # Calculate confidence
        predictions['confidence'] = phenotype_profile.confidence_score * 0.7 + 0.3

        # Clip all values to reasonable ranges
        predictions['recovery_likelihood'] = np.clip(predictions['recovery_likelihood'], 0, 1)
        predictions['expected_improvement'] = np.clip(predictions['expected_improvement'], 0, 1)
        predictions['time_to_plateau'] = max(4, min(16, predictions['time_to_plateau']))

        return predictions