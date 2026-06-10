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

# ==========================================================================
# EXPANDED REFERENCE SET (recall boosters)
# More Canadian public bodies that are plausible Bonfire/Euna customers. These
# feed both slug generation and the geo reference set.
# ==========================================================================

# --- Additional municipalities (incl. many under 20k) ---------------------
MUNICIPALITIES_ADDITIONAL: List[Tuple[str, str]] = [
    # Ontario
    ("Cobourg", "ON"), ("Collingwood", "ON"), ("Midland", "ON"), ("Owen Sound", "ON"),
    ("Brant", "ON"), ("Centre Wellington", "ON"), ("Wasaga Beach", "ON"), ("Fort Erie", "ON"),
    ("Grimsby", "ON"), ("Lincoln", "ON"), ("Pelham", "ON"), ("Thorold", "ON"),
    ("Port Colborne", "ON"), ("Wilmot", "ON"), ("Woolwich", "ON"), ("Tillsonburg", "ON"),
    ("Ingersoll", "ON"), ("Strathroy-Caradoc", "ON"), ("Cornwall", "ON"), ("Pembroke", "ON"),
    ("Petawawa", "ON"), ("Hawkesbury", "ON"), ("Carleton Place", "ON"), ("Smiths Falls", "ON"),
    ("Cobalt", "ON"), ("Kenora", "ON"), ("Dryden", "ON"), ("Elliot Lake", "ON"),
    ("Kapuskasing", "ON"), ("Temiskaming Shores", "ON"), ("Hearst", "ON"),
    ("Huntsville", "ON"), ("Bracebridge", "ON"), ("Gravenhurst", "ON"), ("Parry Sound", "ON"),
    ("Essa", "ON"), ("New Tecumseth", "ON"), ("Springwater", "ON"), ("Oro-Medonte", "ON"),
    ("Selwyn", "ON"), ("Scugog", "ON"), ("Uxbridge", "ON"), ("Brock", "ON"),
    ("Saugeen Shores", "ON"), ("South Bruce Peyninsula", "ON"), ("Hanover", "ON"),
    ("Greater Napanee", "ON"), ("Loyalist", "ON"), ("Prince Edward County", "ON"),
    ("Wellington North", "ON"), ("Mapleton", "ON"), ("North Grenville", "ON"),
    ("Russell", "ON"), ("Clarence-Rockland", "ON"), ("The Nation", "ON"),
    # Quebec
    ("Boisbriand", "QC"), ("Sainte-Therese", "QC"), ("Mont-Royal", "QC"), ("Cote Saint-Luc", "QC"),
    ("Pointe-Claire", "QC"), ("Kirkland", "QC"), ("Beaconsfield", "QC"), ("Vaudreuil-Dorion", "QC"),
    ("Sainte-Julie", "QC"), ("Saint-Bruno-de-Montarville", "QC"), ("Varennes", "QC"),
    ("Candiac", "QC"), ("La Prairie", "QC"), ("Saint-Constant", "QC"), ("Saint-Lambert", "QC"),
    ("Magog", "QC"), ("Thetford Mines", "QC"), ("Sept-Iles", "QC"), ("Baie-Comeau", "QC"),
    ("Alma", "QC"), ("Val-d'Or", "QC"), ("Amos", "QC"), ("Joliette", "QC"),
    ("Sainte-Marie", "QC"), ("Cowansville", "QC"), ("Lachute", "QC"), ("Beauharnois", "QC"),
    ("Gaspe", "QC"), ("Matane", "QC"), ("Riviere-du-Loup", "QC"),
    # British Columbia
    ("Squamish", "BC"), ("Whistler", "BC"), ("Pitt Meadows", "BC"), ("Sechelt", "BC"),
    ("Powell River", "BC"), ("Parksville", "BC"), ("Qualicum Beach", "BC"), ("Comox", "BC"),
    ("Salmon Arm", "BC"), ("Summerland", "BC"), ("Cranbrook", "BC"), ("Fernie", "BC"),
    ("Nelson", "BC"), ("Trail", "BC"), ("Castlegar", "BC"), ("Williams Lake", "BC"),
    ("Quesnel", "BC"), ("Terrace", "BC"), ("Kitimat", "BC"), ("Prince Rupert", "BC"),
    ("Fort St. John", "BC"), ("Dawson Creek", "BC"), ("Port Alberni", "BC"), ("Oak Bay", "BC"),
    ("Esquimalt", "BC"), ("Central Saanich", "BC"), ("North Cowichan", "BC"), ("Sidney", "BC"),
    ("Revelstoke", "BC"), ("Rossland", "BC"), ("View Royal", "BC"), ("Sooke", "BC"),
    # Alberta
    ("Brooks", "AB"), ("Wetaskiwin", "AB"), ("Canmore", "AB"), ("High River", "AB"),
    ("Strathmore", "AB"), ("Stony Plain", "AB"), ("Morinville", "AB"), ("Hinton", "AB"),
    ("Whitecourt", "AB"), ("Olds", "AB"), ("Innisfail", "AB"), ("Taber", "AB"),
    ("Banff", "AB"), ("Drayton Valley", "AB"), ("Coaldale", "AB"), ("Blackfalds", "AB"),
    # Manitoba / Saskatchewan
    ("Morden", "MB"), ("Dauphin", "MB"), ("The Pas", "MB"), ("Flin Flon", "MB"),
    ("Melfort", "SK"), ("Weyburn", "SK"), ("Humboldt", "SK"), ("Meadow Lake", "SK"),
    ("Kindersley", "SK"),
    # Atlantic / North
    ("Amherst", "NS"), ("Bridgewater", "NS"), ("Yarmouth", "NS"), ("Antigonish", "NS"),
    ("Wolfville", "NS"), ("Stellarton", "NS"), ("Oromocto", "NB"), ("Sackville", "NB"),
    ("Woodstock", "NB"), ("Campbellton", "NB"), ("Shediac", "NB"),
    ("Gander", "NL"), ("Stephenville", "NL"), ("Clarenville", "NL"), ("Labrador City", "NL"),
    ("Stratford", "PE"), ("Cornwall", "PE"),
    ("Hay River", "NT"), ("Dawson City", "YT"), ("Rankin Inlet", "NU"),
]

# --- Public library systems -----------------------------------------------
LIBRARIES: List[Tuple] = [
    ("Toronto Public Library", "ON"), ("Ottawa Public Library", "ON"),
    ("Vancouver Public Library", "BC"), ("Calgary Public Library", "AB"),
    ("Edmonton Public Library", "AB"), ("Winnipeg Public Library", "MB"),
    ("Mississauga Library", "ON"), ("Hamilton Public Library", "ON"),
    ("London Public Library", "ON"), ("Brampton Library", "ON"),
    ("Markham Public Library", "ON"), ("Halifax Public Libraries", "NS"),
    ("Burlington Public Library", "ON"), ("Richmond Hill Public Library", "ON"),
    ("Greater Victoria Public Library", "BC"), ("Regina Public Library", "SK"),
    ("Saskatoon Public Library", "SK"), ("Fraser Valley Regional Library", "BC"),
    ("Okanagan Regional Library", "BC"),
]

# --- Airport authorities --------------------------------------------------
AIRPORTS: List[Tuple] = [
    ("Greater Toronto Airports Authority", "ON", "Toronto Pearson"),
    ("Vancouver Airport Authority", "BC", "YVR"),
    ("Calgary Airport Authority", "AB"), ("Edmonton International Airport", "AB"),
    ("Ottawa International Airport Authority", "ON"), ("Winnipeg Airports Authority", "MB"),
    ("Halifax International Airport Authority", "NS"),
    ("Aeroports de Montreal", "QC", "Montreal-Trudeau"),
    ("Greater Moncton International Airport", "NB"),
    ("Regina Airport Authority", "SK"), ("Saskatoon Airport Authority", "SK"),
    ("Victoria Airport Authority", "BC"), ("Kelowna International Airport", "BC"),
    ("Thunder Bay International Airport", "ON"),
    ("St. John's International Airport Authority", "NL"),
    ("London International Airport", "ON"),
]

# --- Crown corporations & provincial agencies -----------------------------
CROWN_CORPS: List[Tuple] = [
    ("BC Ferries", "BC"), ("Insurance Corporation of British Columbia", "BC", "ICBC"),
    ("BC Housing", "BC"), ("BC Lottery Corporation", "BC", "BCLC"),
    ("WorkSafeBC", "BC"), ("TransLink", "BC"),
    ("Liquor Control Board of Ontario", "ON", "LCBO"), ("Ontario Power Generation", "ON", "OPG"),
    ("Metrolinx", "ON"), ("Infrastructure Ontario", "ON"), ("eHealth Ontario", "ON"),
    ("Workplace Safety and Insurance Board", "ON", "WSIB"),
    ("Hydro-Quebec", "QC"), ("Societe des alcools du Quebec", "QC", "SAQ"),
    ("Loto-Quebec", "QC"), ("Investissement Quebec", "QC"),
    ("Saskatchewan Government Insurance", "SK", "SGI"),
    ("Manitoba Public Insurance", "MB", "MPI"), ("Manitoba Liquor and Lotteries", "MB"),
    ("Alberta Gaming Liquor and Cannabis", "AB", "AGLC"), ("Travel Alberta", "AB"),
    ("Nova Scotia Liquor Corporation", "NS", "NSLC"),
    ("Nalcor Energy", "NL"), ("Newfoundland and Labrador Hydro", "NL"),
    ("Canada Post", ""), ("Via Rail", ""), ("Canada Mortgage and Housing Corporation", "", "CMHC"),
]

# --- First Nations, tribal councils, Indigenous organizations --------------
FIRST_NATIONS: List[Tuple] = [
    ("Six Nations of the Grand River", "ON"), ("Mississaugas of the Credit First Nation", "ON"),
    ("Wikwemikong Unceded Territory", "ON"), ("Nishnawbe Aski Nation", "ON"),
    ("Membertou First Nation", "NS"), ("Eskasoni First Nation", "NS"),
    ("Millbrook First Nation", "NS"), ("Tk'emlups te Secwepemc", "BC"),
    ("Musqueam Indian Band", "BC"), ("Squamish Nation", "BC"), ("Tsleil-Waututh Nation", "BC"),
    ("Westbank First Nation", "BC"), ("Cowichan Tribes", "BC"), ("Osoyoos Indian Band", "BC"),
    ("Saddle Lake Cree Nation", "AB"), ("Tsuut'ina Nation", "AB"),
    ("Blood Tribe", "AB"), ("Cowessess First Nation", "SK"),
    ("File Hills Qu'Appelle Tribal Council", "SK"), ("Southern Chiefs Organization", "MB"),
    ("Assembly of First Nations", ""), ("Metis Nation of Ontario", "ON"),
]

# --- Conservation authorities (Ontario) -----------------------------------
CONSERVATION_AUTHORITIES: List[Tuple] = [
    ("Toronto and Region Conservation Authority", "ON", "TRCA"),
    ("Credit Valley Conservation", "ON"), ("Conservation Halton", "ON"),
    ("Grand River Conservation Authority", "ON"), ("Lake Simcoe Region Conservation Authority", "ON"),
    ("Nottawasaga Valley Conservation Authority", "ON"),
    ("Hamilton Conservation Authority", "ON"), ("Otonabee Conservation", "ON"),
    ("Upper Thames River Conservation Authority", "ON"),
    ("Conservation Authorities of Ontario", "ON"),
    ("Rideau Valley Conservation Authority", "ON"),
    ("South Nation Conservation", "ON"), ("Ganaraska Region Conservation Authority", "ON"),
]

# --- BC regional districts -------------------------------------------------
REGIONAL_DISTRICTS: List[Tuple] = [
    ("Capital Regional District", "BC", "CRD"),
    ("Regional District of Nanaimo", "BC"), ("Cowichan Valley Regional District", "BC"),
    ("Comox Valley Regional District", "BC"), ("Fraser Valley Regional District", "BC"),
    ("Regional District of Central Okanagan", "BC"),
    ("Regional District of Okanagan-Similkameen", "BC"),
    ("Thompson-Nicola Regional District", "BC"), ("Columbia Shuswap Regional District", "BC"),
    ("Regional District of North Okanagan", "BC"), ("Cariboo Regional District", "BC"),
    ("Strathcona Regional District", "BC"), ("Sunshine Coast Regional District", "BC"),
    ("Squamish-Lillooet Regional District", "BC"),
]

# --- Additional colleges / CEGEPs / universities --------------------------
EDUCATION_ADDITIONAL: List[Tuple] = [
    ("Cambrian College", "ON"), ("Sault College", "ON"), ("Canadore College", "ON"),
    ("Lambton College", "ON"), ("St. Clair College", "ON"), ("La Cite collegiale", "ON"),
    ("College Boreal", "ON"), ("Northern College", "ON"),
    ("Vancouver Community College", "BC"), ("Coast Mountain College", "BC"),
    ("College of New Caledonia", "BC"), ("North Island College", "BC"),
    ("Northern Lights College", "BC"), ("Justice Institute of British Columbia", "BC"),
    ("Emily Carr University of Art and Design", "BC"),
    ("Grande Prairie Regional College", "AB"), ("Keyano College", "AB"),
    ("Lakeland College", "AB"), ("Medicine Hat College", "AB"), ("Olds College", "AB"),
    ("Portage College", "AB"), ("NorQuest College", "AB"),
    ("Dawson College", "QC"), ("Vanier College", "QC"), ("John Abbott College", "QC"),
    ("Champlain College", "QC"), ("Cegep de Sainte-Foy", "QC"),
    ("Parkland College", "SK"), ("Great Plains College", "SK"), ("Carlton Trail College", "SK"),
    ("University College of the North", "MB"),
    ("Nova Scotia Agricultural College", "NS"),
    ("College of the Rockies", "BC"), ("Yukon University", "YT"),
    ("Aurora College", "NT"), ("Nunavut Arctic College", "NU"),
]

# --- Additional health bodies / hospitals ---------------------------------
HEALTH_ADDITIONAL: List[Tuple] = [
    ("Unity Health Toronto", "ON"), ("University Health Network", "ON", "UHN"),
    ("Sunnybrook Health Sciences Centre", "ON"), ("The Hospital for Sick Children", "ON", "SickKids"),
    ("Hamilton Health Sciences", "ON"), ("London Health Sciences Centre", "ON"),
    ("The Ottawa Hospital", "ON"), ("Trillium Health Partners", "ON"),
    ("Niagara Health", "ON"), ("Grand River Hospital", "ON"),
    ("Providence Health Care", "BC"), ("BC Cancer", "BC"),
    ("Children's Hospital of Eastern Ontario", "ON", "CHEO"),
    ("Sinai Health", "ON"), ("Michael Garron Hospital", "ON"),
    ("Centre hospitalier de l'Universite de Montreal", "QC", "CHUM"),
    ("McGill University Health Centre", "QC", "MUHC"),
    ("Stollery Children's Hospital", "AB"), ("Alberta Precision Laboratories", "AB"),
]

# --- Housing authorities --------------------------------------------------
HOUSING: List[Tuple] = [
    ("Toronto Community Housing", "ON"), ("Ottawa Community Housing", "ON"),
    ("BC Housing", "BC"), ("Capital Region Housing", "AB"),
    ("Calgary Housing Company", "AB"), ("Manitoba Housing", "MB"),
    ("Saskatchewan Housing Corporation", "SK"), ("Waterloo Region Housing", "ON"),
    ("Peel Living", "ON"), ("Niagara Regional Housing", "ON"),
]

# ==========================================================================
# REGISTRY — single source of truth consumed by slug generation AND geo, so
# adding a list here automatically flows to both (no drift).
# ==========================================================================
CURATED_COLLECTIONS: List[Tuple[List[Tuple], str]] = [
    (PORT_AUTHORITIES, "port_authority"),
    (HEALTH_AUTHORITIES, "health"),
    (HEALTH_ADDITIONAL, "health"),
    (UNIVERSITIES_COLLEGES, "education"),
    (EDUCATION_ADDITIONAL, "education"),
    (TRANSIT_AGENCIES, "transit"),
    (SCHOOL_BOARDS, "school_board"),
    (UTILITIES_POLICE_WATER, "utility_police_water"),
    (LIBRARIES, "library"),
    (AIRPORTS, "airport"),
    (CROWN_CORPS, "crown_corp"),
    (FIRST_NATIONS, "first_nation"),
    (CONSERVATION_AUTHORITIES, "conservation"),
    (REGIONAL_DISTRICTS, "municipality"),  # region forms are useful here
    (HOUSING, "housing"),
]


def all_municipalities() -> List[Tuple[str, str]]:
    """Offline municipality fallback: the >20k list plus the additional towns."""
    seen = set()
    out: List[Tuple[str, str]] = []
    for name, prov in (*MUNICIPALITIES_OVER_20K, *MUNICIPALITIES_ADDITIONAL):
        key = (name.lower(), prov)
        if key not in seen:
            seen.add(key)
            out.append((name, prov))
    return out
