"""`python -m tl_character_creator.gui [FILE]`: open the character creator."""

import sys

from .app import main

if __name__ == "__main__":
    sys.exit(main())
