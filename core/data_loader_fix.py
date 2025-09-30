"""
Quick fix for timestamp parsing issues
"""

import pandas as pd
from dateutil import parser

def fix_timestamp_parsing():
    """
    Add this to data_loader.py to handle various timestamp formats
    """

    def parse_flexible_timestamp(timestamp_str):
        """Parse timestamp with multiple format support"""
        try:
            # Try ISO format with timezone
            return pd.to_datetime(timestamp_str)
        except:
            try:
                # Try dateutil parser (handles many formats)
                return parser.parse(timestamp_str)
            except:
                # Fallback: try without timezone
                if 'T' in timestamp_str:
                    # Remove timezone info
                    base_time = timestamp_str.split('-')[0] if '-' in timestamp_str else timestamp_str
                    return pd.to_datetime(base_time)
                return None

    return parse_flexible_timestamp

# Usage in data_loader.py:
# df['Timestamp'] = df['Timestamp'].apply(parse_flexible_timestamp)