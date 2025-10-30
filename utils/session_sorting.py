"""
Utility for sorting session names numerically (I1, I2, ..., I10, I11, ...)
"""

def sort_sessions_numerically(sessions):
    """
    Sort session names numerically instead of alphabetically.
    Handles formats like 'I1', 'I2', ..., 'I10', 'I11', etc.

    Returns sorted list.
    """
    def extract_number(session_name):
        """Extract numeric part from session name like 'I10' -> 10"""
        import re
        match = re.search(r'(\d+)', str(session_name))
        return int(match.group(1)) if match else 0

    return sorted(sessions, key=extract_number)
