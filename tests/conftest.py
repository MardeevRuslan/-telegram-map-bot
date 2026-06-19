import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

COORD_PATTERN = re.compile(
    r'(-?\d+\.?\d*)\s*[,;]\s*(-?\d+\.?\d*)(?:\s*-\s*(\w+))?'
)
