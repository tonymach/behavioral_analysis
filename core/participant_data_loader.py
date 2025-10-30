"""
Participant Demographics and Clinical Data Loader

Loads and manages participant metadata including demographics,
medical history, and clinical characteristics.

Author: Claude (Anthropic)
Date: 2025-10-15
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


class ParticipantDataLoader:
    """Load and manage participant demographics and clinical data."""

    def __init__(self, demographics_path: Optional[Path] = None):
        """
        Initialize demographics loader.

        Args:
            demographics_path: Path to FAR_demographics.csv
                             (defaults to root Flight directory)
        """
        if demographics_path is None:
            demographics_path = Path("/Users/anthonymachula/Documents/Flight/FAR_demographics.csv")

        self.demographics_path = Path(demographics_path)
        self._demographics_df = None
        self._participant_cache = {}

    def load_demographics(self) -> pd.DataFrame:
        """
        Load demographics CSV and standardize column names.

        Returns:
            DataFrame with standardized column names
        """
        if self._demographics_df is not None:
            return self._demographics_df

        if not self.demographics_path.exists():
            raise FileNotFoundError(
                f"Demographics file not found: {self.demographics_path}"
            )

        # Load CSV
        df = pd.read_csv(self.demographics_path)

        # Standardize column names (snake_case)
        column_mapping = {
            'Participant ID': 'participant_id',
            'Age': 'age',
            'DOB': 'dob',
            'Assessment Date': 'assessment_date',
            'Sex': 'sex',
            'Gender Identity': 'gender_identity',
            'Dominant Hand': 'dominant_hand',
            'Education': 'education',
            'Ethnicity': 'ethnicity',
            'Work Status': 'work_status',
            'Occupation': 'occupation',
            'Sports/Activities': 'sports_activities',
            'Sport Start': 'sport_start',
            'Current Injury': 'current_injury',
            'Injury Date': 'injury_date',
            'Injury >48hrs': 'injury_48hrs',
            'Injury >3wks': 'injury_3wks',
            'ADHD': 'adhd',
            'Learning Disorder': 'learning_disorder',
            'Special Education': 'special_education',
            'Mental Health Treatment': 'mental_health_treatment',
            'Migraine/Headache': 'migraine',
            'Family Migraine History': 'family_migraine',
            'Current Medications': 'current_medications',
            'Medication List': 'medication_list',
            'Menstrual Status': 'menstrual_status',
            'Birth Control': 'birth_control',
            'Regular Period': 'regular_period',
            'Cycle Length': 'cycle_length',
            'Last Period': 'last_period',
            'Period Duration': 'period_duration',
            'Alcohol Use': 'alcohol_use',
            'Drinks per Day': 'drinks_per_day',
            '6+ Drinks Occasion': 'heavy_drinking',
            'Marijuana Use': 'marijuana_use'
        }

        df = df.rename(columns=column_mapping)

        # Convert boolean fields
        bool_fields = [
            'current_injury', 'adhd', 'learning_disorder',
            'special_education', 'mental_health_treatment',
            'migraine', 'family_migraine', 'current_medications'
        ]

        for field in bool_fields:
            if field in df.columns:
                df[field] = df[field].map({
                    'Yes': True,
                    'No': False,
                    'N/A': None,
                    'Not specified': None
                })

        # Handle missing values
        df = df.replace({
            'N/A': None,
            'Not provided': None,
            'Not specified': None,
            '': None
        })

        # Cache the dataframe
        self._demographics_df = df

        return df

    def get_participant_demographics(self, participant_id: str) -> Dict:
        """
        Get demographics for a single participant.

        Args:
            participant_id: Participant ID (e.g., 'FAR1')

        Returns:
            Dictionary with all demographic fields

        Raises:
            KeyError: If participant not found
        """
        # Check cache first
        if participant_id in self._participant_cache:
            return self._participant_cache[participant_id]

        # Load demographics if not already loaded
        df = self.load_demographics()

        # Find participant
        participant_data = df[df['participant_id'] == participant_id]

        if len(participant_data) == 0:
            raise KeyError(f"Participant {participant_id} not found in demographics")

        # Convert to dict (first row)
        demo_dict = participant_data.iloc[0].to_dict()

        # Convert NaN to None
        demo_dict = {k: (None if pd.isna(v) else v) for k, v in demo_dict.items()}

        # Cache and return
        self._participant_cache[participant_id] = demo_dict
        return demo_dict

    def get_all_participants(self) -> List[str]:
        """
        Get list of all participant IDs in demographics file.

        Returns:
            List of participant IDs
        """
        df = self.load_demographics()
        return sorted(df['participant_id'].tolist())

    def validate_participant(self, participant_id: str) -> bool:
        """
        Check if participant exists in demographics.

        Args:
            participant_id: Participant ID to check

        Returns:
            True if participant exists, False otherwise
        """
        participants = self.get_all_participants()
        return participant_id in participants

    def get_demographics_summary(self) -> Dict:
        """
        Get summary statistics for demographics.

        Returns:
            Dictionary with summary stats
        """
        df = self.load_demographics()

        summary = {
            'n_participants': len(df),
            'age_mean': df['age'].mean(),
            'age_std': df['age'].std(),
            'age_range': (df['age'].min(), df['age'].max()),
            'sex_distribution': df['sex'].value_counts().to_dict(),
            'dominant_hand_distribution': df['dominant_hand'].value_counts().to_dict(),
            'education_distribution': df['education'].value_counts().to_dict(),
            'adhd_count': df['adhd'].sum() if 'adhd' in df.columns else 0,
            'migraine_count': df['migraine'].sum() if 'migraine' in df.columns else 0,
            'mental_health_treatment_count': df['mental_health_treatment'].sum()
                if 'mental_health_treatment' in df.columns else 0
        }

        return summary

    def merge_with_dataframe(
        self,
        data_df: pd.DataFrame,
        participant_col: str = 'participant'
    ) -> pd.DataFrame:
        """
        Merge demographics with existing dataframe.

        Args:
            data_df: DataFrame with participant column
            participant_col: Name of participant ID column in data_df

        Returns:
            Merged DataFrame with demographics added
        """
        demographics_df = self.load_demographics()

        # Merge on participant ID
        merged = data_df.merge(
            demographics_df,
            left_on=participant_col,
            right_on='participant_id',
            how='left'
        )

        return merged

    def get_field_description(self, field_name: str) -> str:
        """
        Get human-readable description of a field.

        Args:
            field_name: Standardized field name

        Returns:
            Description string
        """
        descriptions = {
            'participant_id': 'Participant ID (FAR1-FAR8)',
            'age': 'Age in years',
            'sex': 'Biological sex (Male/Female)',
            'dominant_hand': 'Dominant hand (Right/Left)',
            'education': 'Education level',
            'ethnicity': 'Self-reported ethnicity',
            'adhd': 'ADHD diagnosis (True/False)',
            'learning_disorder': 'Learning disorder diagnosis',
            'migraine': 'History of migraines/headaches',
            'current_medications': 'Currently taking medications',
            'medication_list': 'List of current medications',
            'alcohol_use': 'Frequency of alcohol use',
            'marijuana_use': 'Frequency of marijuana use',
            'sports_activities': 'Sports and physical activities',
            'current_injury': 'Currently injured',
            'mental_health_treatment': 'History of mental health treatment'
        }

        return descriptions.get(field_name, field_name)

    def filter_participants(self, **criteria) -> List[str]:
        """
        Filter participants by demographic criteria.

        Args:
            **criteria: Field-value pairs to filter on
                       (e.g., sex='Female', adhd=True)

        Returns:
            List of participant IDs matching criteria

        Example:
            loader.filter_participants(sex='Female', adhd=True)
            # Returns ['FAR2', 'FAR6']
        """
        df = self.load_demographics()

        # Apply each criterion
        mask = pd.Series([True] * len(df))

        for field, value in criteria.items():
            if field in df.columns:
                mask &= (df[field] == value)

        filtered = df[mask]
        return sorted(filtered['participant_id'].tolist())


# Convenience function for backward compatibility
def load_participant_demographics(participant_id: str) -> Dict:
    """
    Load demographics for a single participant.

    Args:
        participant_id: Participant ID (e.g., 'FAR1')

    Returns:
        Dictionary with demographic fields
    """
    loader = ParticipantDataLoader()
    return loader.get_participant_demographics(participant_id)
