"""
Daily Logbook Loader
Loads daily symptom tracking data from CompleteLogBookSet.xlsx
Compatible with UnifiedDataLoader infrastructure
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Optional


class LogbookLoader:
    """Load and process daily symptom logbook data"""

    SYMPTOM_COLUMNS = [
        'Headache', 'Nausea', 'Vomiting', 'BalanceProblems', 'Dizziness',
        'Fatigue', 'SensitivityToLight', 'SensitivityToNoise', 'Numbness/Tingling',
        'FeelingMentallyFoggy', 'FeelingSlowedDown', 'DifficultyConcentrating',
        'DifficultyRemembering', 'Drowsiness', 'SleepingLessThanUsual',
        'SleepingMoreThanUsual', 'TroubleFallingAsleep', 'Irritability',
        'Sadness', 'Nervousness', 'FeelingMoreEmotional'
    ]

    def __init__(self, data_path: Optional[Path] = None):
        """
        Initialize logbook loader

        Args:
            data_path: Path to CompleteLogBookSet.xlsx (defaults to standard location)
        """
        if data_path is None:
            # Default to standard location
            self.data_path = Path(__file__).parent.parent / 'data' / 'CompleteLogBookSet.xlsx'
        else:
            self.data_path = Path(data_path)

        if not self.data_path.exists():
            raise FileNotFoundError(f"Logbook file not found: {self.data_path}")

    def load_participant(self, participant_id: str) -> pd.DataFrame:
        """
        Load symptom log for a specific participant

        Args:
            participant_id: Participant ID (e.g., 'FAR1', 'FAR2')

        Returns:
            DataFrame with Date, all symptom columns, and Sum
        """
        try:
            # Read the sheet (first row contains column names)
            df_raw = pd.read_excel(self.data_path, sheet_name=participant_id)

            # Extract column names from first row
            col_names = df_raw.iloc[0].values.tolist()

            # Skip first row and use extracted names as columns
            df = pd.read_excel(self.data_path, sheet_name=participant_id, skiprows=[0])
            df.columns = col_names

            # Convert Date column to datetime
            df['Date'] = pd.to_datetime(df['Date'])

            # Calculate Sum if missing
            if 'Sum' not in df.columns or df['Sum'].isna().any():
                symptom_cols = [col for col in self.SYMPTOM_COLUMNS if col in df.columns]
                df['Sum'] = df[symptom_cols].sum(axis=1)

            # Calculate subscale scores if missing (based on SCAT symptom clustering)
            # Physical symptoms
            if 'Physical' not in df.columns and 'Physical ' not in df.columns:
                physical_symptoms = ['Headache', 'Nausea', 'Vomiting', 'BalanceProblems',
                                    'Dizziness', 'Fatigue', 'SensitivityToLight',
                                    'SensitivityToNoise', 'Numbness/Tingling']
                physical_cols = [col for col in physical_symptoms if col in df.columns]
                df['Physical'] = df[physical_cols].sum(axis=1)

            # Cognitive/Thinking symptoms
            if 'Thinking' not in df.columns:
                thinking_symptoms = ['FeelingMentallyFoggy', 'FeelingSlowedDown',
                                    'DifficultyConcentrating', 'DifficultyRemembering']
                thinking_cols = [col for col in thinking_symptoms if col in df.columns]
                df['Thinking'] = df[thinking_cols].sum(axis=1)

            # Emotional symptoms
            if 'Emotional' not in df.columns:
                emotional_symptoms = ['Irritability', 'Sadness', 'Nervousness', 'FeelingMoreEmotional']
                emotional_cols = [col for col in emotional_symptoms if col in df.columns]
                df['Emotional'] = df[emotional_cols].sum(axis=1)

            # Sleep symptoms
            if 'Sleep' not in df.columns and 'Sleep ' not in df.columns:
                sleep_symptoms = ['Drowsiness', 'SleepingLessThanUsual',
                                 'SleepingMoreThanUsual', 'TroubleFallingAsleep']
                sleep_cols = [col for col in sleep_symptoms if col in df.columns]
                df['Sleep'] = df[sleep_cols].sum(axis=1)

            # Add day number (consecutive from intervention start)
            df = df.sort_values('Date').reset_index(drop=True)
            df['Day'] = range(1, len(df) + 1)

            # Add participant ID column
            df['Participant'] = participant_id

            return df

        except Exception as e:
            raise ValueError(f"Error loading {participant_id}: {e}")

    def load_all_participants(self) -> Dict[str, pd.DataFrame]:
        """
        Load symptom logs for all participants

        Returns:
            Dictionary mapping participant ID to DataFrame
        """
        # Get sheet names (these are participant IDs)
        xl = pd.ExcelFile(self.data_path)
        participants = xl.sheet_names

        results = {}
        for participant in participants:
            try:
                results[participant] = self.load_participant(participant)
            except Exception as e:
                print(f"Warning: Could not load {participant}: {e}")

        return results

    def get_combined_dataframe(self) -> pd.DataFrame:
        """
        Load all participants and combine into single DataFrame

        Returns:
            Combined DataFrame with all participants
        """
        all_data = self.load_all_participants()
        return pd.concat(all_data.values(), ignore_index=True)

    def get_available_participants(self) -> list:
        """Get list of available participant IDs"""
        xl = pd.ExcelFile(self.data_path)
        return xl.sheet_names


def load_logbook_data(participant_id: Optional[str] = None) -> pd.DataFrame:
    """
    Convenience function to load logbook data

    Args:
        participant_id: If provided, load single participant. Otherwise load all.

    Returns:
        DataFrame with symptom data
    """
    loader = LogbookLoader()

    if participant_id:
        return loader.load_participant(participant_id)
    else:
        return loader.get_combined_dataframe()


if __name__ == '__main__':
    # Test the loader
    loader = LogbookLoader()

    print("Available participants:", loader.get_available_participants())

    # Test loading single participant
    df = loader.load_participant('FAR1')
    print(f"\nFAR1 symptom data:")
    print(f"  Shape: {df.shape}")
    print(f"  Date range: {df['Date'].min()} to {df['Date'].max()}")
    print(f"  Days tracked: {len(df)}")
    print(f"  Mean total symptoms: {df['Sum'].mean():.1f}")
