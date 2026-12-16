# ==============================================================================
# STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
# Copyright (c) 2026 Eric J. Stegner 
#
# Licensed for non-commercial use only. Original headers must remain intact.
#
# The author would like to hear from you. If you use this project, make 
# modifications, have a bug to report or have suggestions for future updates, 
# send an email to: angstpunk+STORM@gmail.com
# ==============================================================================

# smaug_area_reader.py
from smaug_parser import parse_area_file

def main():
    area_file_path = 'newdark.are'

    try:
        # Read the area file safely
        with open(area_file_path, encoding='latin-1') as f:
            area_data = f.read()

        # Parse the area file
        area = parse_area_file(area_data)

        # Ensure attributes exist before accessing
        mobiles_count = len(getattr(area, 'mobiles', []))
        objects_count = len(getattr(area, 'objects', []))
        rooms_count = len(getattr(area, 'rooms', []))

        print(f"Mobiles: {mobiles_count}, Objects: {objects_count}, Rooms: {rooms_count}")

    except FileNotFoundError:
        print(f"Error: File '{area_file_path}' not found.")
    except UnicodeDecodeError:
        print(f"Error: Could not decode '{area_file_path}' with latin-1 encoding.")
    except ImportError:
        print("Error: The 'smaug_parser' module is not installed or not found.")
    except Exception as e:
        print(f"Unexpected error: {e}")

if __name__ == "__main__":
    main()
