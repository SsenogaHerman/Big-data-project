"""Configuration settings for the Patent Intelligence Dashboard.

This module contains centralized configuration for database paths, color schemes,
and domain mappings used throughout the dashboard.
"""

from pathlib import Path

# Database configuration
DB_PATH = Path("data/patents_mapped.db")

# Chart colors
COLORS = {
    'primary': '#1f77b4',
    'secondary': '#ff7f0e',
    'success': '#2ca02c',
    'danger': '#d62728',
    'warning': '#ff9800',
    'info': '#17a2b8'
}

# WIPO sector colors (for multi-line charts)
SECTOR_COLORS = {
    'Electrical engineering': '#1f77b4',
    'Chemistry': '#ff7f0e',
    'Instruments': '#2ca02c',
    'Mechanical engineering': '#d62728',
    'Other fields': '#9467bd'
}

# CPC section names (A-H, Y)
CPC_SECTIONS = {
    'A': 'Human Necessities',
    'B': 'Operations & Transport',
    'C': 'Chemistry & Metallurgy',
    'D': 'Textiles & Paper',
    'E': 'Fixed Constructions',
    'F': 'Mechanical Engineering',
    'G': 'Physics',
    'H': 'Electricity',
    'Y': 'General Tagging'
}

# Country code to full name mapping for choropleth maps
COUNTRY_CODE_TO_NAME = {
    'US': 'United States',
    'JP': 'Japan',
    'DE': 'Germany',
    'CN': 'China',
    'KR': 'South Korea',
    'TW': 'Taiwan',
    'GB': 'United Kingdom',
    'CA': 'Canada',
    'FR': 'France',
    'CH': 'Switzerland',
    'IN': 'India',
    'IT': 'Italy',
    'NL': 'Netherlands',
    'IL': 'Israel',
    'SE': 'Sweden',
    'AU': 'Australia',
    'BE': 'Belgium',
    'AT': 'Austria',
    'FI': 'Finland',
    'DK': 'Denmark',
    'ES': 'Spain',
    'NO': 'Norway',
    'SG': 'Singapore',
    'RU': 'Russia',
    'BR': 'Brazil',
    'MX': 'Mexico',
    'IE': 'Ireland',
    'NZ': 'New Zealand',
    'PL': 'Poland',
    'HK': 'Hong Kong',
    'MY': 'Malaysia',
    'TH': 'Thailand',
    'ZA': 'South Africa',
    'CZ': 'Czech Republic',
    'HU': 'Hungary',
    'GR': 'Greece',
    'PT': 'Portugal',
    'TR': 'Turkey',
    'AR': 'Argentina',
    'CL': 'Chile',
    'CO': 'Colombia',
    'PH': 'Philippines',
    'ID': 'Indonesia',
    'VN': 'Vietnam',
    'EG': 'Egypt',
    'SA': 'Saudi Arabia',
    'AE': 'United Arab Emirates',
    'LU': 'Luxembourg',
    'RO': 'Romania',
    'SK': 'Slovakia',
    'SI': 'Slovenia',
    'HR': 'Croatia',
    'BG': 'Bulgaria',
    'LT': 'Lithuania',
    'LV': 'Latvia',
    'EE': 'Estonia',
    'IS': 'Iceland',
    'MT': 'Malta',
    'CY': 'Cyprus'
}
