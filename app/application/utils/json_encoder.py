import json
import uuid
from datetime import date
from datetime import datetime
from decimal import Decimal


class CustomJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle UUID, Decimal and datetime objects"""

    def default(self, o):
        """Serialize UUID, Decimal and datetime objects to string for JSON serialization"""
        if isinstance(o, (uuid.UUID | Decimal)):
            return str(o)
        if isinstance(o, (datetime | date)):
            return o.isoformat()
        return super().default(o)
