"""Baked-in Canadian reference data.

Two jobs:
  1. Seed slug generation (names of municipalities and public bodies that are
     likely Bonfire/Euna customers).
  2. Back the geo-classifier (place names, provinces, institution names, and
     Canadian phone area codes used to decide canada vs needs_review).

Entries are ``(name, province_abbrev, *aliases)``.  ``province_abbrev`` may be
``""`` when a body is national/multi-province.  Aliases are alternate names
(e.g. "Port of Halifax") that also feed slug generation and name matching.

The municipality list is the offline fallback for when the Statistics Canada
census-subdivision download is unavailable; it targets municipalities over
~20k population across all provinces and territories.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

# --- Provinces / territories ---------------------------------------------
PROVINCES: Dict[str, str] = {
    "Alberta": "AB",
    "British Columbia": "BC",
    "Manitoba": "MB",
    "New Brunswick": "NB",
    "Newfoundland and Labrador": "NL",
    "Nova Scotia": "NS",
    "Ontario": "ON",
    "Prince Edward Island": "PE",
    "Quebec": "QC",
    "Saskatchewan": "SK",
    "Northwest Territories": "NT",
    "Nunavut": "NU",
    "Yukon": "YT",
}

# Lowercased name/abbrev forms for text matching (incl. common French spelling).
PROVINCE_TOKENS = {
    "alberta", "ab",
    "british columbia", "bc", "colombie-britannique",
    "manitoba", "mb",
    "new brunswick", "nb", "nouveau-brunswick",
    "newfoundland", "newfoundland and labrador", "nl", "labrador",
    "nova scotia", "ns", "nouvelle-ecosse", "nouvelle-écosse",
    "ontario", "on",
    "prince edward island", "pe", "pei", "ile-du-prince-edouard",
    "quebec", "québec", "qc",
    "saskatchewan", "sk",
    "northwest territories", "nt",
    "nunavut", "nu",
    "yukon", "yt",
}

# Canadian NANP area codes (geographic, established).
CANADIAN_AREA_CODES = {
    "204", "226", "236", "249", "250", "263", "289",
    "306", "343", "354", "365", "367", "368", "382", "387",
    "403", "416", "418", "428", "431", "437", "438", "450", "468", "474",
    "506", "514", "519", "548", "579", "581", "584", "587",
    "604", "613", "639", "647", "672", "683",
    "705", "709", "742", "753", "778", "780", "782",
    "807", "819", "825", "867", "873", "879",
    "902", "905",
}

# --- Municipalities over ~20k population (offline fallback) ---------------
MUNICIPALITIES_OVER_20K: List[Tuple[str, str]] = [
    # Ontario
    ("Toronto", "ON"), ("Ottawa", "ON"), ("Mississauga", "ON"), ("Brampton", "ON"),
    ("Hamilton", "ON"), ("London", "ON"), ("Markham", "ON"), ("Vaughan", "ON"),
    ("Kitchener", "ON"), ("Windsor", "ON"), ("Richmond Hill", "ON"), ("Oakville", "ON"),
    ("Burlington", "ON"), ("Greater Sudbury", "ON"), ("Oshawa", "ON"), ("Barrie", "ON"),
    ("St. Catharines", "ON"), ("Cambridge", "ON"), ("Kingston", "ON"), ("Guelph", "ON"),
    ("Whitby", "ON"), ("Ajax", "ON"), ("Thunder Bay", "ON"), ("Waterloo", "ON"),
    ("Brantford", "ON"), ("Pickering", "ON"), ("Niagara Falls", "ON"), ("Peterborough", "ON"),
    ("Sault Ste. Marie", "ON"), ("Kawartha Lakes", "ON"), ("Sarnia", "ON"), ("Caledon", "ON"),
    ("Welland", "ON"), ("North Bay", "ON"), ("Belleville", "ON"), ("Cornwall", "ON"),
    ("Chatham-Kent", "ON"), ("Clarington", "ON"), ("Newmarket", "ON"), ("Aurora", "ON"),
    ("Milton", "ON"), ("Halton Hills", "ON"), ("St. Thomas", "ON"), ("Woodstock", "ON"),
    ("Stratford", "ON"), ("Orangeville", "ON"), ("Timmins", "ON"), ("Quinte West", "ON"),
    ("Orillia", "ON"), ("Brockville", "ON"), ("Innisfil", "ON"), ("Georgina", "ON"),
    ("Bradford West Gwillimbury", "ON"), ("Tecumseh", "ON"), ("Leamington", "ON"),
    # Quebec
    ("Montreal", "QC"), ("Quebec City", "QC"), ("Laval", "QC"), ("Gatineau", "QC"),
    ("Longueuil", "QC"), ("Sherbrooke", "QC"), ("Saguenay", "QC"), ("Levis", "QC"),
    ("Trois-Rivieres", "QC"), ("Terrebonne", "QC"), ("Saint-Jean-sur-Richelieu", "QC"),
    ("Repentigny", "QC"), ("Brossard", "QC"), ("Drummondville", "QC"), ("Saint-Jerome", "QC"),
    ("Granby", "QC"), ("Blainville", "QC"), ("Saint-Hyacinthe", "QC"), ("Shawinigan", "QC"),
    ("Dollard-des-Ormeaux", "QC"), ("Rimouski", "QC"), ("Chateauguay", "QC"),
    ("Victoriaville", "QC"), ("Mascouche", "QC"), ("Salaberry-de-Valleyfield", "QC"),
    ("Rouyn-Noranda", "QC"), ("Sorel-Tracy", "QC"), ("Mirabel", "QC"), ("Boucherville", "QC"),
    # British Columbia
    ("Vancouver", "BC"), ("Surrey", "BC"), ("Burnaby", "BC"), ("Richmond", "BC"),
    ("Abbotsford", "BC"), ("Coquitlam", "BC"), ("Kelowna", "BC"), ("Saanich", "BC"),
    ("Delta", "BC"), ("Kamloops", "BC"), ("Nanaimo", "BC"), ("Victoria", "BC"),
    ("Chilliwack", "BC"), ("Maple Ridge", "BC"), ("Prince George", "BC"),
    ("New Westminster", "BC"), ("Port Coquitlam", "BC"), ("North Vancouver", "BC"),
    ("West Vancouver", "BC"), ("Vernon", "BC"), ("Penticton", "BC"), ("Campbell River", "BC"),
    ("Courtenay", "BC"), ("Mission", "BC"), ("Langley", "BC"), ("Port Moody", "BC"),
    ("White Rock", "BC"), ("Langford", "BC"),
    # Alberta
    ("Calgary", "AB"), ("Edmonton", "AB"), ("Red Deer", "AB"), ("Lethbridge", "AB"),
    ("St. Albert", "AB"), ("Medicine Hat", "AB"), ("Grande Prairie", "AB"), ("Airdrie", "AB"),
    ("Spruce Grove", "AB"), ("Leduc", "AB"), ("Fort Saskatchewan", "AB"), ("Okotoks", "AB"),
    ("Cochrane", "AB"), ("Lloydminster", "AB"), ("Camrose", "AB"), ("Beaumont", "AB"),
    ("Sylvan Lake", "AB"), ("Chestermere", "AB"),
    # Manitoba
    ("Winnipeg", "MB"), ("Brandon", "MB"), ("Steinbach", "MB"), ("Winkler", "MB"),
    ("Portage la Prairie", "MB"), ("Thompson", "MB"), ("Selkirk", "MB"),
    # Saskatchewan
    ("Saskatoon", "SK"), ("Regina", "SK"), ("Prince Albert", "SK"), ("Moose Jaw", "SK"),
    ("Swift Current", "SK"), ("Yorkton", "SK"), ("North Battleford", "SK"), ("Estevan", "SK"),
    ("Warman", "SK"), ("Martensville", "SK"),
    # Nova Scotia
    ("Halifax", "NS"), ("Cape Breton", "NS"), ("Truro", "NS"), ("New Glasgow", "NS"),
    ("Kentville", "NS"),
    # New Brunswick
    ("Moncton", "NB"), ("Saint John", "NB"), ("Fredericton", "NB"), ("Dieppe", "NB"),
    ("Riverview", "NB"), ("Quispamsis", "NB"), ("Miramichi", "NB"), ("Edmundston", "NB"),
    ("Bathurst", "NB"),
    # Newfoundland and Labrador
    ("St. John's", "NL"), ("Conception Bay South", "NL"), ("Mount Pearl", "NL"),
    ("Corner Brook", "NL"), ("Paradise", "NL"), ("Grand Falls-Windsor", "NL"),
    # Prince Edward Island
    ("Charlottetown", "PE"), ("Summerside", "PE"),
    # Territories
    ("Whitehorse", "YT"), ("Yellowknife", "NT"), ("Iqaluit", "NU"),
]

# --- Port authorities -----------------------------------------------------
PORT_AUTHORITIES: List[Tuple] = [
    ("Vancouver Fraser Port Authority", "BC", "Port of Vancouver"),
    ("Prince Rupert Port Authority", "BC", "Port of Prince Rupert"),
    ("Nanaimo Port Authority", "BC", "Port of Nanaimo"),
    ("Port Alberni Port Authority", "BC", "Port of Port Alberni"),
    ("Montreal Port Authority", "QC", "Port of Montreal"),
    ("Quebec Port Authority", "QC", "Port of Quebec"),
    ("Trois-Rivieres Port Authority", "QC", "Port of Trois-Rivieres"),
    ("Saguenay Port Authority", "QC", "Port of Saguenay"),
    ("Sept-Iles Port Authority", "QC", "Port of Sept-Iles"),
    ("Halifax Port Authority", "NS", "Port of Halifax"),
    ("Belledune Port Authority", "NB", "Port of Belledune"),
    ("Saint John Port Authority", "NB", "Port of Saint John"),
    ("Toronto Port Authority", "ON", "PortsToronto", "Port of Toronto"),
    ("Hamilton-Oshawa Port Authority", "ON", "HOPA Ports", "Port of Hamilton"),
    ("Windsor Port Authority", "ON", "Port of Windsor"),
    ("Thunder Bay Port Authority", "ON", "Port of Thunder Bay"),
]

# --- Health authorities ---------------------------------------------------
HEALTH_AUTHORITIES: List[Tuple] = [
    ("Nova Scotia Health", "NS", "NSHA"),
    ("IWK Health Centre", "NS", "IWK Health"),
    ("Vancouver Coastal Health", "BC"),
    ("Fraser Health", "BC"),
    ("Interior Health", "BC"),
    ("Island Health", "BC", "Vancouver Island Health Authority"),
    ("Northern Health", "BC"),
    ("Provincial Health Services Authority", "BC"),
    ("Alberta Health Services", "AB", "AHS"),
    ("Saskatchewan Health Authority", "SK"),
    ("Shared Health Manitoba", "MB", "Shared Health"),
    ("Ontario Health", "ON"),
    ("Horizon Health Network", "NB"),
    ("Vitalite Health Network", "NB"),
    ("Eastern Health", "NL"),
    ("Central Health", "NL"),
    ("Western Health", "NL"),
]

# --- Universities & colleges ----------------------------------------------
UNIVERSITIES_COLLEGES: List[Tuple] = [
    # Ontario universities
    ("University of Toronto", "ON"), ("York University", "ON"),
    ("Toronto Metropolitan University", "ON"), ("McMaster University", "ON"),
    ("University of Ottawa", "ON"), ("University of Waterloo", "ON"),
    ("Western University", "ON"), ("Queen's University", "ON"),
    ("Carleton University", "ON"), ("University of Guelph", "ON"),
    ("Brock University", "ON"), ("Wilfrid Laurier University", "ON"),
    ("Trent University", "ON"), ("Lakehead University", "ON"),
    ("Laurentian University", "ON"), ("OCAD University", "ON"),
    ("University of Windsor", "ON"), ("Ontario Tech University", "ON"),
    ("Nipissing University", "ON"),
    # Ontario colleges
    ("Seneca College", "ON"), ("Centennial College", "ON"), ("Humber College", "ON"),
    ("George Brown College", "ON"), ("Sheridan College", "ON"), ("Conestoga College", "ON"),
    ("Mohawk College", "ON"), ("Fanshawe College", "ON"), ("Algonquin College", "ON"),
    ("Durham College", "ON"), ("Fleming College", "ON"), ("Niagara College", "ON"),
    ("Georgian College", "ON"), ("Confederation College", "ON"), ("Loyalist College", "ON"),
    ("St. Lawrence College", "ON"),
    # Quebec
    ("McGill University", "QC"), ("Concordia University", "QC"),
    ("Universite de Montreal", "QC"), ("Universite Laval", "QC"),
    ("Universite de Sherbrooke", "QC"), ("Bishop's University", "QC"),
    ("Polytechnique Montreal", "QC"), ("HEC Montreal", "QC"),
    # British Columbia
    ("University of British Columbia", "BC"), ("Simon Fraser University", "BC"),
    ("University of Victoria", "BC"), ("University of Northern British Columbia", "BC"),
    ("Thompson Rivers University", "BC"), ("Kwantlen Polytechnic University", "BC"),
    ("Vancouver Island University", "BC"), ("Royal Roads University", "BC"),
    ("Capilano University", "BC"), ("British Columbia Institute of Technology", "BC", "BCIT"),
    ("Langara College", "BC"), ("Douglas College", "BC"), ("Camosun College", "BC"),
    ("Okanagan College", "BC"), ("Selkirk College", "BC"),
    # Alberta
    ("University of Alberta", "AB"), ("University of Calgary", "AB"),
    ("University of Lethbridge", "AB"), ("MacEwan University", "AB"),
    ("Mount Royal University", "AB"), ("Athabasca University", "AB"),
    ("Southern Alberta Institute of Technology", "AB", "SAIT"),
    ("Northern Alberta Institute of Technology", "AB", "NAIT"),
    ("Bow Valley College", "AB"), ("Red Deer Polytechnic", "AB"),
    # Manitoba
    ("University of Manitoba", "MB"), ("University of Winnipeg", "MB"),
    ("Brandon University", "MB"), ("Red River College Polytechnic", "MB"),
    ("Assiniboine Community College", "MB"),
    # Saskatchewan
    ("University of Saskatchewan", "SK"), ("University of Regina", "SK"),
    ("Saskatchewan Polytechnic", "SK"),
    # Nova Scotia
    ("Dalhousie University", "NS"), ("Saint Mary's University", "NS"),
    ("Acadia University", "NS"), ("Mount Saint Vincent University", "NS"),
    ("Cape Breton University", "NS"), ("St. Francis Xavier University", "NS"),
    ("Nova Scotia Community College", "NS", "NSCC"),
    # New Brunswick
    ("University of New Brunswick", "NB"), ("Mount Allison University", "NB"),
    ("St. Thomas University", "NB"), ("Universite de Moncton", "NB"),
    ("New Brunswick Community College", "NB", "NBCC"),
    # Newfoundland / PEI
    ("Memorial University of Newfoundland", "NL"),
    ("College of the North Atlantic", "NL"),
    ("University of Prince Edward Island", "PE"), ("Holland College", "PE"),
]

# --- Transit agencies -----------------------------------------------------
TRANSIT_AGENCIES: List[Tuple] = [
    ("TransLink", "BC", "South Coast British Columbia Transportation Authority"),
    ("BC Transit", "BC"),
    ("Metrolinx", "ON"), ("GO Transit", "ON"),
    ("Toronto Transit Commission", "ON", "TTC"),
    ("OC Transpo", "ON"),
    ("Societe de transport de Montreal", "QC", "STM"),
    ("Societe de transport de l'Outaouais", "QC", "STO"),
    ("Reseau de transport de la Capitale", "QC", "RTC"),
    ("Calgary Transit", "AB"), ("Edmonton Transit Service", "AB", "ETS"),
    ("Winnipeg Transit", "MB"), ("Saskatoon Transit", "SK"), ("Regina Transit", "SK"),
    ("York Region Transit", "ON"), ("Durham Region Transit", "ON"),
    ("MiWay", "ON", "Mississauga Transit"), ("Brampton Transit", "ON"),
    ("Grand River Transit", "ON"), ("Hamilton Street Railway", "ON", "HSR"),
    ("Halifax Transit", "NS"), ("exo", "QC"),
]

# --- School boards --------------------------------------------------------
SCHOOL_BOARDS: List[Tuple] = [
    ("Toronto District School Board", "ON", "TDSB"),
    ("Toronto Catholic District School Board", "ON", "TCDSB"),
    ("Peel District School Board", "ON"),
    ("York Region District School Board", "ON"),
    ("Ottawa-Carleton District School Board", "ON", "OCDSB"),
    ("Durham District School Board", "ON"),
    ("Dufferin-Peel Catholic District School Board", "ON"),
    ("Halton District School Board", "ON"),
    ("Waterloo Region District School Board", "ON"),
    ("Hamilton-Wentworth District School Board", "ON"),
    ("Thames Valley District School Board", "ON"),
    ("Vancouver School Board", "BC"), ("Surrey Schools", "BC"),
    ("Calgary Board of Education", "AB"), ("Calgary Catholic School District", "AB"),
    ("Edmonton Public Schools", "AB"), ("Edmonton Catholic Schools", "AB"),
    ("Winnipeg School Division", "MB"),
    ("Halifax Regional Centre for Education", "NS"),
    ("English Montreal School Board", "QC"),
]

# --- Utilities / police / water boards ------------------------------------
UTILITIES_POLICE_WATER: List[Tuple] = [
    # Utilities
    ("BC Hydro", "BC"), ("FortisBC", "BC"), ("Hydro One", "ON"), ("Toronto Hydro", "ON"),
    ("Alectra Utilities", "ON"), ("Hydro Ottawa", "ON"), ("Hydro-Quebec", "QC"),
    ("EPCOR", "AB"), ("ENMAX", "AB"), ("ATCO", "AB"), ("FortisAlberta", "AB"),
    ("SaskPower", "SK"), ("SaskEnergy", "SK"), ("Manitoba Hydro", "MB"),
    ("Nova Scotia Power", "NS"), ("NB Power", "NB"), ("Newfoundland Power", "NL"),
    # Regional governments (also big procurement shops)
    ("Metro Vancouver", "BC"),
    ("Regional Municipality of York", "ON", "York Region"),
    ("Regional Municipality of Peel", "ON", "Peel Region"),
    ("Regional Municipality of Durham", "ON", "Durham Region"),
    ("Regional Municipality of Halton", "ON", "Halton Region"),
    ("Regional Municipality of Waterloo", "ON", "Region of Waterloo"),
    ("Regional Municipality of Niagara", "ON", "Niagara Region"),
    # Police
    ("Toronto Police Service", "ON"), ("Peel Regional Police", "ON"),
    ("York Regional Police", "ON"), ("Ottawa Police Service", "ON"),
    ("Vancouver Police Department", "BC"), ("Calgary Police Service", "AB"),
    ("Edmonton Police Service", "AB"), ("Durham Regional Police", "ON"),
    ("Halton Regional Police", "ON"), ("Niagara Regional Police", "ON"),
    ("Waterloo Regional Police", "ON"), ("Halifax Regional Police", "NS"),
    ("Winnipeg Police Service", "MB"), ("Saskatoon Police Service", "SK"),
    # Water
    ("Halifax Water", "NS"), ("EPCOR Water", "AB"),
    ("Greater Vancouver Water District", "BC"),
]
