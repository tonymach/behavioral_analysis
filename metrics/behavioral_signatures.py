"""
Composite Behavioral Signatures Module.
Creates multi-dimensional behavioral profiles combining cognitive, spatial, visual, and motor domains.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import json

from config.constants import (
    FREQUENT_CHECKER_THRESHOLD,
    RARE_CHECKER_THRESHOLD,
    HIGH_PERFORMER_THRESHOLD,
    LOW_PERFORMER_THRESHOLD
)


class BehavioralDomain(Enum):
    """Behavioral analysis domains."""
    COGNITIVE = "cognitive"
    SPATIAL = "spatial"
    VISUAL = "visual"
    MOTOR = "motor"


@dataclass
class CognitiveSignature:
    """Cognitive behavioral signature."""
    menu_check_rate: float  # Checks per minute
    memory_span: float  # Average items between checks
    cognitive_flexibility: float  # Strategy switching rate
    error_recovery_time: float  # Time to recover from errors
    working_memory_load: float  # Estimated load (0-1)
    decision_latency: float  # Time to make decisions


@dataclass
class SpatialSignature:
    """Spatial behavioral signature."""
    movement_range: float  # Total area covered
    path_complexity: float  # Entropy of movement patterns
    space_utilization: float  # Efficiency of space use
    preferred_quadrant: Optional[str]  # Dominant working area
    exploration_rate: float  # New areas visited over time
    spatial_memory_use: float  # Return to successful locations


@dataclass
class VisualSignature:
    """Visual behavioral signature."""
    gaze_efficiency: float  # Directness of gaze patterns
    scan_strategy: str  # 'systematic', 'random', 'focused'
    attention_distribution: float  # Entropy of attention
    fixation_stability: float  # Average fixation duration
    peripheral_awareness: float  # Detection of peripheral targets
    visual_search_speed: float  # Time to locate targets


@dataclass
class MotorSignature:
    """Motor behavioral signature."""
    movement_smoothness: float  # Jerk-based metric
    targeting_accuracy: float  # Final position accuracy
    movement_stability: float  # Tremor/variability
    reaction_speed: float  # Movement initiation time
    coordination_index: float  # Head-hand coordination
    fatigue_resistance: float  # Performance over time


@dataclass
class BehavioralPhenotype:
    """Complete behavioral phenotype classification."""
    primary_type: str  # Main phenotype category
    confidence: float  # Classification confidence
    secondary_traits: List[str]  # Additional characteristics
    strengths: List[str]  # Areas of high performance
    weaknesses: List[str]  # Areas needing improvement
    recommendations: List[str]  # Suggested interventions


@dataclass
class CompositeBehavioralSignature:
    """Complete multi-dimensional behavioral signature."""
    cognitive: CognitiveSignature
    spatial: SpatialSignature
    visual: VisualSignature
    motor: MotorSignature
    phenotype: BehavioralPhenotype
    composite_scores: Dict[str, float]
    timestamp: str


class BehavioralSignatureAnalyzer:
    """Analyze and create composite behavioral signatures."""

    def __init__(self, events_df: pd.DataFrame, continuous_df: pd.DataFrame,
                 working_memory_metrics: Dict, uncertainty_metrics: Dict,
                 path_metrics: Dict, station_metrics: Dict):
        """
        Initialize behavioral signature analyzer.

        Args:
            events_df: Event data
            continuous_df: Continuous tracking data
            working_memory_metrics: Results from WorkingMemoryAnalyzer
            uncertainty_metrics: Results from UncertaintyDetector
            path_metrics: Results from PathEfficiencyCalculator
            station_metrics: Results from StationAnalyzer
        """
        self.events = events_df
        self.continuous = continuous_df
        self.wm_metrics = working_memory_metrics
        self.uncertainty_metrics = uncertainty_metrics
        self.path_metrics = path_metrics
        self.station_metrics = station_metrics

    def create_complete_signature(self) -> CompositeBehavioralSignature:
        """
        Create a complete behavioral signature.

        Returns:
            CompositeBehavioralSignature object
        """
        # Generate domain-specific signatures
        cognitive_sig = self._create_cognitive_signature()
        spatial_sig = self._create_spatial_signature()
        visual_sig = self._create_visual_signature()
        motor_sig = self._create_motor_signature()

        # Classify phenotype
        phenotype = self._classify_phenotype(cognitive_sig, spatial_sig, visual_sig, motor_sig)

        # Calculate composite scores
        composite_scores = self._calculate_composite_scores(
            cognitive_sig, spatial_sig, visual_sig, motor_sig
        )

        return CompositeBehavioralSignature(
            cognitive=cognitive_sig,
            spatial=spatial_sig,
            visual=visual_sig,
            motor=motor_sig,
            phenotype=phenotype,
            composite_scores=composite_scores,
            timestamp=pd.Timestamp.now().isoformat()
        )

    def _create_cognitive_signature(self) -> CognitiveSignature:
        """Create cognitive behavioral signature."""
        # Calculate menu check rate
        menu_checks = self.events[self.events['Type'] == 18]  # BUTTON_PRESS
        duration_minutes = self.events['RelativeTime'].max() / 60
        menu_check_rate = len(menu_checks) / duration_minutes if duration_minutes > 0 else 0

        # Get memory span from working memory metrics
        memory_span = self.wm_metrics.get('memory_spans', {}).get('average_span', 3)

        # Calculate cognitive flexibility (strategy switches)
        flexibility = self._calculate_cognitive_flexibility()

        # Calculate error recovery time
        error_recovery = self._calculate_error_recovery_time()

        # Estimate working memory load
        wm_load = 1 - (memory_span / 6)  # Normalized to 0-1

        # Calculate decision latency
        decision_latency = self._calculate_decision_latency()

        return CognitiveSignature(
            menu_check_rate=menu_check_rate,
            memory_span=memory_span,
            cognitive_flexibility=flexibility,
            error_recovery_time=error_recovery,
            working_memory_load=wm_load,
            decision_latency=decision_latency
        )

    def _create_spatial_signature(self) -> SpatialSignature:
        """Create spatial behavioral signature."""
        # Get movement metrics
        movement_range = self._calculate_movement_range()
        path_complexity = self._calculate_path_entropy()

        # Get from path metrics if available
        if self.path_metrics:
            space_utilization = self.path_metrics.get('global_efficiency', {}).get('combined_efficiency', 0.5)
        else:
            space_utilization = 0.5

        # Determine preferred quadrant
        preferred_quadrant = self._identify_preferred_quadrant()

        # Calculate exploration rate
        exploration_rate = self._calculate_exploration_rate()

        # Calculate spatial memory use
        spatial_memory = self._calculate_spatial_memory_use()

        return SpatialSignature(
            movement_range=movement_range,
            path_complexity=path_complexity,
            space_utilization=space_utilization,
            preferred_quadrant=preferred_quadrant,
            exploration_rate=exploration_rate,
            spatial_memory_use=spatial_memory
        )

    def _create_visual_signature(self) -> VisualSignature:
        """Create visual behavioral signature."""
        # Check if gaze data is available
        has_gaze = any(col in self.continuous.columns for col in ['Gaze_X', 'Gaze_Y', 'Gaze_Z'])

        if has_gaze:
            gaze_efficiency = self._calculate_gaze_efficiency()
            scan_strategy = self._classify_scan_strategy()
            attention_distribution = self._calculate_attention_entropy()
            fixation_stability = self._calculate_fixation_stability()
        else:
            # Use default values when no gaze data
            gaze_efficiency = 0.5
            scan_strategy = 'unknown'
            attention_distribution = 0.5
            fixation_stability = 0.5

        # These can be estimated from controller data
        peripheral_awareness = self._estimate_peripheral_awareness()
        visual_search_speed = self._calculate_visual_search_speed()

        return VisualSignature(
            gaze_efficiency=gaze_efficiency,
            scan_strategy=scan_strategy,
            attention_distribution=attention_distribution,
            fixation_stability=fixation_stability,
            peripheral_awareness=peripheral_awareness,
            visual_search_speed=visual_search_speed
        )

    def _create_motor_signature(self) -> MotorSignature:
        """Create motor behavioral signature."""
        # Calculate movement smoothness
        smoothness = self._calculate_movement_smoothness()

        # Get targeting accuracy from station metrics
        if self.station_metrics:
            accuracy_scores = [m.success_rate for m in self.station_metrics.values()]
            targeting_accuracy = np.mean(accuracy_scores) if accuracy_scores else 0.5
        else:
            targeting_accuracy = 0.5

        # Calculate movement stability (inverse of tremor)
        stability = 1 - self.uncertainty_metrics.get('average_tremor', 0)

        # Calculate reaction speed
        reaction_speed = self._calculate_reaction_speed()

        # Calculate coordination index
        coordination = self._calculate_coordination_index()

        # Calculate fatigue resistance
        fatigue_resistance = self._calculate_fatigue_resistance()

        return MotorSignature(
            movement_smoothness=smoothness,
            targeting_accuracy=targeting_accuracy,
            movement_stability=stability,
            reaction_speed=reaction_speed,
            coordination_index=coordination,
            fatigue_resistance=fatigue_resistance
        )

    def _classify_phenotype(self, cognitive: CognitiveSignature,
                           spatial: SpatialSignature,
                           visual: VisualSignature,
                           motor: MotorSignature) -> BehavioralPhenotype:
        """
        Classify behavioral phenotype based on signatures.

        Args:
            cognitive: Cognitive signature
            spatial: Spatial signature
            visual: Visual signature
            motor: Motor signature

        Returns:
            BehavioralPhenotype classification
        """
        # Calculate percentile ranks for key metrics
        menu_check_percentile = self._calculate_percentile(cognitive.menu_check_rate, [0, 10])
        accuracy_percentile = self._calculate_percentile(motor.targeting_accuracy, [0, 1])
        movement_percentile = self._calculate_percentile(spatial.movement_range, [0, 10])

        # Determine primary type
        primary_type = 'mixed_strategy'  # Default
        confidence = 0.5
        secondary_traits = []

        # Cautious Checker
        if menu_check_percentile > FREQUENT_CHECKER_THRESHOLD and accuracy_percentile > 0.7:
            primary_type = 'cautious_checker'
            confidence = 0.8
            secondary_traits = ['high_accuracy', 'frequent_verification']

        # Confident Performer
        elif menu_check_percentile < RARE_CHECKER_THRESHOLD and motor.reaction_speed > 0.7:
            primary_type = 'confident_performer'
            confidence = 0.8
            secondary_traits = ['fast_decisions', 'risk_tolerant']

        # Error-Driven Checker
        elif cognitive.error_recovery_time > 3 and menu_check_percentile > 0.5:
            primary_type = 'error_driven_checker'
            confidence = 0.7
            secondary_traits = ['reactive_strategy', 'learns_from_mistakes']

        # Spatial Explorer
        elif movement_percentile > 0.75 and spatial.exploration_rate > 0.6:
            primary_type = 'spatial_explorer'
            confidence = 0.75
            secondary_traits = ['uses_space', 'embodied_cognition']

        # Identify strengths and weaknesses
        strengths = []
        weaknesses = []

        # Cognitive
        if cognitive.memory_span > 4:
            strengths.append('strong_working_memory')
        elif cognitive.memory_span < 3:
            weaknesses.append('limited_working_memory')

        # Motor
        if motor.targeting_accuracy > HIGH_PERFORMER_THRESHOLD:
            strengths.append('high_accuracy')
        elif motor.targeting_accuracy < LOW_PERFORMER_THRESHOLD:
            weaknesses.append('low_accuracy')

        # Visual
        if visual.gaze_efficiency > 0.7:
            strengths.append('efficient_visual_search')
        elif visual.gaze_efficiency < 0.3:
            weaknesses.append('inefficient_visual_search')

        # Spatial
        if spatial.space_utilization > 0.7:
            strengths.append('efficient_space_use')
        elif spatial.space_utilization < 0.3:
            weaknesses.append('poor_space_utilization')

        # Generate recommendations
        recommendations = self._generate_recommendations(
            primary_type, strengths, weaknesses
        )

        return BehavioralPhenotype(
            primary_type=primary_type,
            confidence=confidence,
            secondary_traits=secondary_traits,
            strengths=strengths,
            weaknesses=weaknesses,
            recommendations=recommendations
        )

    def _calculate_composite_scores(self, cognitive: CognitiveSignature,
                                   spatial: SpatialSignature,
                                   visual: VisualSignature,
                                   motor: MotorSignature) -> Dict[str, float]:
        """Calculate composite performance scores."""
        scores = {}

        # Overall performance score
        scores['overall_performance'] = np.mean([
            motor.targeting_accuracy,
            1 - cognitive.working_memory_load,
            spatial.space_utilization,
            visual.gaze_efficiency
        ])

        # Adaptability score
        scores['adaptability'] = np.mean([
            cognitive.cognitive_flexibility,
            spatial.exploration_rate,
            motor.coordination_index
        ])

        # Efficiency score
        scores['efficiency'] = np.mean([
            spatial.space_utilization,
            visual.gaze_efficiency,
            motor.movement_smoothness
        ])

        # Stability score
        scores['stability'] = np.mean([
            motor.movement_stability,
            visual.fixation_stability,
            1 - cognitive.working_memory_load
        ])

        # Learning potential
        scores['learning_potential'] = np.mean([
            cognitive.cognitive_flexibility,
            spatial.spatial_memory_use,
            motor.fatigue_resistance
        ])

        # Clip all scores to [0, 1]
        for key in scores:
            scores[key] = np.clip(scores[key], 0, 1)

        return scores

    # Helper methods for calculating specific metrics

    def _calculate_cognitive_flexibility(self) -> float:
        """Calculate rate of strategy switching."""
        # Look for changes in movement patterns
        if not self.path_metrics:
            return 0.5

        strategies = self.path_metrics.get('movement_strategies', {}).get('strategies', {})
        total_moves = sum(strategies.values())

        if total_moves == 0:
            return 0

        # Higher diversity = higher flexibility
        strategy_entropy = 0
        for count in strategies.values():
            if count > 0:
                p = count / total_moves
                strategy_entropy -= p * np.log2(p)

        # Normalize to 0-1
        max_entropy = np.log2(len(strategies)) if strategies else 1
        return strategy_entropy / max_entropy if max_entropy > 0 else 0

    def _calculate_error_recovery_time(self) -> float:
        """Calculate average time to recover from errors."""
        error_events = self.events[self.events['Type'] == 12]  # INCORRECT_PLACEMENT

        if len(error_events) == 0:
            return 0

        recovery_times = []

        for _, error in error_events.iterrows():
            error_time = error['RelativeTime']

            # Find next successful placement
            success_events = self.events[
                (self.events['RelativeTime'] > error_time) &
                (self.events['Type'] == 11)  # CORRECT_PLACEMENT
            ]

            if len(success_events) > 0:
                recovery_time = success_events.iloc[0]['RelativeTime'] - error_time
                recovery_times.append(recovery_time)

        return np.mean(recovery_times) if recovery_times else 10  # Default high value

    def _calculate_decision_latency(self) -> float:
        """Calculate average decision-making time."""
        # Time from task update to first action
        task_updates = self.events[self.events['Type'] == 10]  # TASK_UPDATE
        object_starts = self.events[self.events['Type'] == 4]  # OBJECT_MOVE_START

        latencies = []

        for _, task in task_updates.iterrows():
            task_time = task['RelativeTime']

            # Find next object manipulation
            next_actions = object_starts[object_starts['RelativeTime'] > task_time]

            if len(next_actions) > 0:
                latency = next_actions.iloc[0]['RelativeTime'] - task_time
                latencies.append(latency)

        return np.mean(latencies) if latencies else 5  # Default

    def _calculate_movement_range(self) -> float:
        """Calculate total movement range."""
        if not all(col in self.continuous.columns for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
            return 0

        positions = self.continuous[['Controller_X', 'Controller_Y', 'Controller_Z']].values

        if len(positions) < 2:
            return 0

        # Calculate bounding box volume
        ranges = np.ptp(positions, axis=0)
        volume = np.prod(ranges)

        return volume

    def _calculate_path_entropy(self) -> float:
        """Calculate entropy of movement patterns."""
        if not all(col in self.continuous.columns for col in ['Controller_X', 'Controller_Z']):
            return 0

        positions = self.continuous[['Controller_X', 'Controller_Z']].dropna().values

        if len(positions) < 10:
            return 0

        # Discretize space into grid
        grid_size = 10
        x_bins = np.linspace(positions[:, 0].min(), positions[:, 0].max(), grid_size)
        z_bins = np.linspace(positions[:, 1].min(), positions[:, 1].max(), grid_size)

        # Count visits to each grid cell
        H, _, _ = np.histogram2d(positions[:, 0], positions[:, 1], bins=[x_bins, z_bins])

        # Calculate entropy
        H = H.flatten()
        H = H[H > 0] / np.sum(H)
        entropy = -np.sum(H * np.log2(H))

        return entropy

    def _identify_preferred_quadrant(self) -> Optional[str]:
        """Identify preferred working quadrant."""
        if not all(col in self.continuous.columns for col in ['Controller_X', 'Controller_Z']):
            return None

        positions = self.continuous[['Controller_X', 'Controller_Z']].dropna().values

        if len(positions) < 10:
            return None

        # Count positions in each quadrant
        quadrants = {
            'front_right': 0,
            'front_left': 0,
            'back_right': 0,
            'back_left': 0
        }

        for pos in positions:
            if pos[0] >= 0 and pos[1] >= 0:
                quadrants['front_right'] += 1
            elif pos[0] < 0 and pos[1] >= 0:
                quadrants['front_left'] += 1
            elif pos[0] >= 0 and pos[1] < 0:
                quadrants['back_right'] += 1
            else:
                quadrants['back_left'] += 1

        # Return dominant quadrant
        return max(quadrants, key=quadrants.get)

    def _calculate_exploration_rate(self) -> float:
        """Calculate rate of exploring new areas."""
        if not all(col in self.continuous.columns for col in ['Controller_X', 'Controller_Z']):
            return 0

        positions = self.continuous[['Controller_X', 'Controller_Z']].dropna().values

        if len(positions) < 10:
            return 0

        # Divide session into time bins
        n_bins = min(10, len(positions) // 100)
        if n_bins < 2:
            return 0

        bin_size = len(positions) // n_bins
        unique_areas_per_bin = []

        for i in range(n_bins):
            bin_positions = positions[i*bin_size:(i+1)*bin_size]

            # Discretize and count unique cells
            if len(bin_positions) > 0:
                discretized = np.round(bin_positions * 10).astype(int)
                unique_cells = len(np.unique(discretized, axis=0))
                unique_areas_per_bin.append(unique_cells)

        # Calculate rate of increase
        if len(unique_areas_per_bin) > 1:
            x = np.arange(len(unique_areas_per_bin))
            z = np.polyfit(x, unique_areas_per_bin, 1)
            exploration_rate = max(0, z[0] / np.mean(unique_areas_per_bin))
        else:
            exploration_rate = 0

        return min(1, exploration_rate)  # Cap at 1

    def _calculate_spatial_memory_use(self) -> float:
        """Calculate use of spatial memory (returning to successful locations)."""
        # This would need more detailed tracking of success locations
        # For now, use station revisit patterns
        if self.station_metrics:
            revisit_rates = [m.revisit_frequency for m in self.station_metrics.values()]
            return np.mean(revisit_rates) / 10 if revisit_rates else 0  # Normalize
        return 0.5

    def _calculate_gaze_efficiency(self) -> float:
        """Calculate efficiency of gaze patterns."""
        if 'Gaze_X' not in self.continuous.columns:
            return 0.5

        gaze_positions = self.continuous[['Gaze_X', 'Gaze_Y', 'Gaze_Z']].dropna().values

        if len(gaze_positions) < 10:
            return 0.5

        # Calculate path length
        path_length = np.sum(np.sqrt(np.sum(np.diff(gaze_positions, axis=0)**2, axis=1)))

        # Calculate span
        span = np.sqrt(np.sum(np.ptp(gaze_positions, axis=0)**2))

        if path_length == 0:
            return 0

        # Efficiency = span / path_length
        efficiency = min(1, span / path_length)

        return efficiency

    def _classify_scan_strategy(self) -> str:
        """Classify visual scanning strategy."""
        if 'Gaze_X' not in self.continuous.columns:
            return 'unknown'

        gaze_x = self.continuous['Gaze_X'].dropna().values

        if len(gaze_x) < 50:
            return 'unknown'

        # Check for systematic scanning (regular patterns)
        autocorr = np.correlate(gaze_x - np.mean(gaze_x), gaze_x - np.mean(gaze_x), mode='same')
        autocorr = autocorr[len(autocorr)//2:]

        # Find peaks in autocorrelation
        from scipy.signal import find_peaks
        peaks, _ = find_peaks(autocorr[:100])  # Look at first 100 lags

        if len(peaks) > 2:
            return 'systematic'
        elif np.std(gaze_x) > 0.5:
            return 'random'
        else:
            return 'focused'

    def _calculate_attention_entropy(self) -> float:
        """Calculate entropy of attention distribution."""
        # Use station attention metrics if available
        if self.station_metrics:
            attention_values = []
            for metrics in self.station_metrics.values():
                attention_values.append(metrics.avg_gaze_duration)

            if attention_values and sum(attention_values) > 0:
                # Normalize
                attention_probs = np.array(attention_values) / sum(attention_values)
                # Calculate entropy
                entropy = -np.sum(attention_probs * np.log2(attention_probs + 1e-10))
                # Normalize
                max_entropy = np.log2(len(attention_values))
                return entropy / max_entropy if max_entropy > 0 else 0

        return 0.5

    def _calculate_fixation_stability(self) -> float:
        """Calculate average fixation stability."""
        if 'Gaze_X' not in self.continuous.columns:
            return 0.5

        # Simple approximation: inverse of gaze velocity variance
        gaze_positions = self.continuous[['Gaze_X', 'Gaze_Y', 'Gaze_Z']].dropna().values

        if len(gaze_positions) < 10:
            return 0.5

        velocities = np.sqrt(np.sum(np.diff(gaze_positions, axis=0)**2, axis=1))
        stability = 1 / (1 + np.var(velocities))

        return stability

    def _estimate_peripheral_awareness(self) -> float:
        """Estimate peripheral target detection ability."""
        # Would need specific peripheral target events
        # For now, use range of gaze positions as proxy
        if 'Gaze_X' in self.continuous.columns:
            gaze_range = self.continuous['Gaze_X'].max() - self.continuous['Gaze_X'].min()
            return min(1, gaze_range / 2)  # Normalize
        return 0.5

    def _calculate_visual_search_speed(self) -> float:
        """Calculate speed of visual target location."""
        # Time from task update to first fixation on target
        # This would need target position data
        # For now, use decision latency as proxy
        latency = self._calculate_decision_latency()
        # Convert to speed (inverse of time, normalized)
        return 1 / (1 + latency / 5)

    def _calculate_movement_smoothness(self) -> float:
        """Calculate movement smoothness using jerk metric."""
        if not all(col in self.continuous.columns for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
            return 0.5

        positions = self.continuous[['Controller_X', 'Controller_Y', 'Controller_Z']].values

        if len(positions) < 10:
            return 0.5

        # Calculate jerk (third derivative of position)
        velocities = np.diff(positions, axis=0)
        accelerations = np.diff(velocities, axis=0)
        jerks = np.diff(accelerations, axis=0)

        if len(jerks) == 0:
            return 0.5

        # Calculate jerk magnitude
        jerk_magnitude = np.sqrt(np.sum(jerks**2, axis=1))
        mean_jerk = np.mean(jerk_magnitude)

        # Convert to smoothness (inverse of jerk)
        smoothness = 1 / (1 + mean_jerk)

        return smoothness

    def _calculate_reaction_speed(self) -> float:
        """Calculate normalized reaction speed."""
        latency = self._calculate_decision_latency()
        # Convert to speed score (0-1, higher = faster)
        return 1 / (1 + latency / 2)

    def _calculate_coordination_index(self) -> float:
        """Calculate head-hand coordination."""
        if not all(col in self.continuous.columns for col in
                  ['HMD_X', 'HMD_Y', 'HMD_Z', 'Controller_X', 'Controller_Y', 'Controller_Z']):
            return 0.5

        head_pos = self.continuous[['HMD_X', 'HMD_Y', 'HMD_Z']].values
        hand_pos = self.continuous[['Controller_X', 'Controller_Y', 'Controller_Z']].values

        if len(head_pos) < 10:
            return 0.5

        # Calculate correlation between head and hand movements
        head_vel = np.diff(head_pos, axis=0)
        hand_vel = np.diff(hand_pos, axis=0)

        if len(head_vel) == 0:
            return 0.5

        # Calculate correlation for each dimension
        correlations = []
        for i in range(3):
            if np.std(head_vel[:, i]) > 0 and np.std(hand_vel[:, i]) > 0:
                corr = np.corrcoef(head_vel[:, i], hand_vel[:, i])[0, 1]
                correlations.append(abs(corr))

        return np.mean(correlations) if correlations else 0.5

    def _calculate_fatigue_resistance(self) -> float:
        """Calculate resistance to fatigue over session."""
        # Compare performance in first vs last third of session
        session_duration = self.events['RelativeTime'].max()
        first_third = self.events[self.events['RelativeTime'] < session_duration / 3]
        last_third = self.events[self.events['RelativeTime'] > 2 * session_duration / 3]

        # Calculate success rates
        first_correct = len(first_third[first_third['Type'] == 11])
        first_total = len(first_third[first_third['Type'].isin([11, 12])])
        first_rate = first_correct / first_total if first_total > 0 else 0

        last_correct = len(last_third[last_third['Type'] == 11])
        last_total = len(last_third[last_third['Type'].isin([11, 12])])
        last_rate = last_correct / last_total if last_total > 0 else 0

        # Fatigue resistance = 1 - performance drop
        if first_rate > 0:
            resistance = min(1, last_rate / first_rate)
        else:
            resistance = 0.5

        return resistance

    def _calculate_percentile(self, value: float, range_vals: List[float]) -> float:
        """Calculate percentile rank of value within range."""
        if len(range_vals) != 2:
            return 0.5

        min_val, max_val = range_vals
        if max_val == min_val:
            return 0.5

        return (value - min_val) / (max_val - min_val)

    def _generate_recommendations(self, phenotype: str, strengths: List[str],
                                 weaknesses: List[str]) -> List[str]:
        """Generate personalized intervention recommendations."""
        recommendations = []

        # Phenotype-specific recommendations
        if phenotype == 'cautious_checker':
            recommendations.append("Gradually reduce menu checking frequency")
            recommendations.append("Build confidence through positive feedback")

        elif phenotype == 'confident_performer':
            recommendations.append("Encourage accuracy over speed occasionally")
            recommendations.append("Introduce more complex challenges")

        elif phenotype == 'error_driven_checker':
            recommendations.append("Practice error prevention strategies")
            recommendations.append("Develop proactive checking routines")

        elif phenotype == 'spatial_explorer':
            recommendations.append("Guide toward more efficient paths")
            recommendations.append("Leverage spatial memory strengths")

        # Weakness-specific recommendations
        if 'limited_working_memory' in weaknesses:
            recommendations.append("Use chunking strategies for sequences")
            recommendations.append("Increase task difficulty gradually")

        if 'low_accuracy' in weaknesses:
            recommendations.append("Slow down for improved accuracy")
            recommendations.append("Practice precision tasks")

        if 'inefficient_visual_search' in weaknesses:
            recommendations.append("Train systematic scanning patterns")
            recommendations.append("Use peripheral vision exercises")

        # Strength-based recommendations
        if 'strong_working_memory' in strengths:
            recommendations.append("Challenge with longer sequences")

        if 'efficient_space_use' in strengths:
            recommendations.append("Increase spatial complexity")

        return recommendations[:5]  # Limit to 5 recommendations