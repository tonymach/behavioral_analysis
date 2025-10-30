"""Core data loading and processing modules."""

# Use simple loader to avoid pandas dependency
try:
    from .data_loader import DataLoader
except ImportError:
    from .simple_data_loader import SimpleDataLoader as DataLoader

try:
    from .event_processor import EventProcessor
except ImportError:
    pass

# Participant demographics loader
try:
    from .participant_data_loader import ParticipantDataLoader
except ImportError:
    pass