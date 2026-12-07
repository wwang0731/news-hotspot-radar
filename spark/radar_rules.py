"""Rules shared by the batch job (radar_batch.py) and the streaming job, so both count the same way.

1. FIPS 10-4 -> ISO 3166-1 alpha-3. GDELT location country codes are FIPS, not ISO: e.g. UK=GBR,
   GM=DEU, CH=CHN (ISO CH is Switzerland = FIPS SZ), AS=AUS (ISO AS is American Samoa = FIPS AQ).
   Oceans, disputed reefs and uninhabited specks map to None and are reported as "unmapped".
2. ~2,000 raw GKG themes -> 20 topic groups a video creator would recognise. Ordered regex rules on the
   theme name: the first rule that matches wins, so every raw theme lands in at most one group.
   Generic tags (LEADER, TAX_FNCACT_*, TAX_ETHNICITY_*, CRISISLEX_CRISISLEXREC, ...) stay unmapped on
   purpose: they appear in a third of all articles and would flatten every signal.
   Not a group: sports. GKG has almost no sports themes (2 of 1,348 articles in the sample matched
   PLAYER/ATHLETE), so a sports topic would be empty. Broad tags such as WB_2432_FRAGILITY_CONFLICT
   and CRISISLEX_T03_DEAD (any death) are left out of conflict_war for the same reason as above.
"""
import re

FIPS_TO_ISO3 = {
    "AA": "ABW", "AC": "ATG", "AE": "ARE", "AF": "AFG", "AG": "DZA", "AJ": "AZE", "AL": "ALB",
    "AM": "ARM", "AN": "AND", "AO": "AGO", "AQ": "ASM", "AR": "ARG", "AS": "AUS", "AU": "AUT",
    "AV": "AIA", "AY": "ATA", "BA": "BHR", "BB": "BRB", "BC": "BWA", "BD": "BMU", "BE": "BEL",
    "BF": "BHS", "BG": "BGD", "BH": "BLZ", "BK": "BIH", "BL": "BOL", "BM": "MMR", "BN": "BEN",
    "BO": "BLR", "BP": "SLB", "BR": "BRA", "BT": "BTN", "BU": "BGR", "BV": "BVT", "BX": "BRN",
    "BY": "BDI", "CA": "CAN", "CB": "KHM", "CD": "TCD", "CE": "LKA", "CF": "COG", "CG": "COD",
    "CH": "CHN", "CI": "CHL", "CJ": "CYM", "CK": "CCK", "CM": "CMR", "CN": "COM", "CO": "COL",
    "CQ": "MNP", "CS": "CRI", "CT": "CAF", "CU": "CUB", "CV": "CPV", "CW": "COK", "CY": "CYP",
    "DA": "DNK", "DJ": "DJI", "DO": "DMA", "DR": "DOM", "EC": "ECU", "EG": "EGY", "EI": "IRL",
    "EK": "GNQ", "EN": "EST", "ER": "ERI", "ES": "SLV", "ET": "ETH", "EZ": "CZE", "FG": "GUF",
    "FI": "FIN", "FJ": "FJI", "FK": "FLK", "FM": "FSM", "FO": "FRO", "FP": "PYF", "FR": "FRA",
    "FS": "ATF", "GA": "GMB", "GB": "GAB", "GG": "GEO", "GH": "GHA", "GI": "GIB", "GJ": "GRD",
    "GK": "GGY", "GL": "GRL", "GM": "DEU", "GP": "GLP", "GQ": "GUM", "GR": "GRC", "GT": "GTM",
    "GV": "GIN", "GY": "GUY", "GZ": "PSE", "HA": "HTI", "HK": "HKG", "HM": "HMD", "HO": "HND",
    "HR": "HRV", "HU": "HUN", "IC": "ISL", "ID": "IDN", "IM": "IMN", "IN": "IND", "IO": "IOT",
    "IR": "IRN", "IS": "ISR", "IT": "ITA", "IV": "CIV", "IZ": "IRQ", "JA": "JPN", "JE": "JEY",
    "JM": "JAM", "JN": "SJM", "JO": "JOR", "KE": "KEN", "KG": "KGZ", "KN": "PRK", "KR": "KIR",
    "KS": "KOR", "KT": "CXR", "KU": "KWT", "KV": "XKX", "KZ": "KAZ", "LA": "LAO", "LE": "LBN",
    "LG": "LVA", "LH": "LTU", "LI": "LBR", "LO": "SVK", "LS": "LIE", "LT": "LSO", "LU": "LUX",
    "LY": "LBY", "MA": "MDG", "MB": "MTQ", "MC": "MAC", "MD": "MDA", "MF": "MYT", "MG": "MNG",
    "MH": "MSR", "MI": "MWI", "MJ": "MNE", "MK": "MKD", "ML": "MLI", "MN": "MCO", "MO": "MAR",
    "MP": "MUS", "MR": "MRT", "MT": "MLT", "MU": "OMN", "MV": "MDV", "MX": "MEX", "MY": "MYS",
    "MZ": "MOZ", "NC": "NCL", "NE": "NIU", "NF": "NFK", "NG": "NER", "NH": "VUT", "NI": "NGA",
    "NL": "NLD", "NN": "SXM", "NO": "NOR", "NP": "NPL", "NR": "NRU", "NS": "SUR", "NU": "NIC",
    "NZ": "NZL", "OD": "SSD", "PA": "PRY", "PC": "PCN", "PE": "PER", "PK": "PAK", "PL": "POL",
    "PM": "PAN", "PO": "PRT", "PP": "PNG", "PS": "PLW", "PU": "GNB", "QA": "QAT", "RB": "SRB",
    "RE": "REU", "RI": "SRB", "RM": "MHL", "RN": "MAF", "RO": "ROU", "RP": "PHL", "RQ": "PRI",
    "RS": "RUS", "RW": "RWA", "SA": "SAU", "SB": "SPM", "SC": "KNA", "SE": "SYC", "SF": "ZAF",
    "SG": "SEN", "SH": "SHN", "SI": "SVN", "SL": "SLE", "SM": "SMR", "SN": "SGP", "SO": "SOM",
    "SP": "ESP", "ST": "LCA", "SU": "SDN", "SV": "SJM", "SW": "SWE", "SX": "SGS", "SY": "SYR",
    "SZ": "CHE", "TB": "BLM", "TD": "TTO", "TH": "THA", "TI": "TJK", "TK": "TCA", "TL": "TKL",
    "TN": "TON", "TO": "TGO", "TP": "STP", "TS": "TUN", "TT": "TLS", "TU": "TUR", "TV": "TUV",
    "TW": "TWN", "TX": "TKM", "TZ": "TZA", "UC": "CUW", "UG": "UGA", "UK": "GBR", "UP": "UKR",
    "US": "USA", "UV": "BFA", "UY": "URY", "UZ": "UZB", "VC": "VCT", "VE": "VEN", "VI": "VGB",
    "VM": "VNM", "VQ": "VIR", "VT": "VAT", "WA": "NAM", "WE": "PSE", "WF": "WLF", "WI": "ESH",
    "WS": "WSM", "WZ": "SWZ", "YI": "SRB", "YM": "YEM", "ZA": "ZMB", "ZI": "ZWE",
    # US minor outlying islands
    "DQ": "UMI", "FQ": "UMI", "HQ": "UMI", "JQ": "UMI", "KQ": "UMI", "LQ": "UMI", "MQ": "UMI",
    "WQ": "UMI",
}
# Known FIPS codes with no country to colour (oceans, disputed reefs, sovereign base areas, ...).
FIPS_NO_COUNTRY = {"OS", "OC", "AT", "AX", "BQ", "BS", "CR", "DX", "EU", "GO", "IP", "JU", "NT",
                   "PF", "PG", "TE"}

# (group, regex on the raw theme name). Order matters: first match wins.
THEME_RULES = [
    ("terrorism", r"^(TERROR|TAX_TERROR_GROUP|EXTREMISM|SUICIDE_ATTACK|RADICALI|WB_2445_NON_STATE_SECURITY)"),
    ("protest_unrest", r"^(PROTEST|STRIKE$|UNREST|RIOT|POLITICAL_TURMOIL|REVOLUTION|COUP|CURFEW|"
                       r"SOC_MASSMURDER|BLOCKADE_PROTEST|DEMONSTRAT)"),
    ("conflict_war", r"^(ARMEDCONFLICT|MILITARY|TAX_MILITARY_TITLE_(SOLDIER|TROOP|GENERAL|COMMANDER)|TAX_WEAPONS|"
                     r"WB_2462_POLITICAL_VIOLENCE|CEASEFIRE|SEIGE|SIEGE|BLOCKADE|WMD|REBEL|INSURGEN|"
                     r"WB_2471_PEACEKEEPING|PEACEKEEPING|DRONES|AIRSTRIKE|ACT_FORCEPOSTURE|MIL_|WAR_|"
                     r"NUCLEAR_WEAPON|TAX_FNCACT_SOLDIER|MILITARY_COOPERATION)"),
    ("corruption_scandal", r"^(CORRUPTION|WB_832_ANTI_CORRUPTION|WB_2024_ANTI_CORRUPTION|WB_2020_BRIBERY|"
                           r"WB_2019_ANTI_CORRUPTION|SCANDAL|WB_2025_INVESTIGATION|FRAUD|EMBEZZLE)"),
    ("crime_justice", r"^(CRIME|SOC_GENERALCRIME|ARREST|TRIAL|WB_840_JUSTICE|WB_1014_CRIMINAL_JUSTICE|"
                      r"WB_2453_ORGANIZED_CRIME|WB_2456_DRUGS|DRUG_|KIDNAP|SEXUAL_|UNGP_CRIME|VANDALIZE|"
                      r"WB_2495_DETENTION|WB_2082_LAW_ENFORCEMENT|TAX_FNCACT_POLICE|EXECUTION|ASSASSINAT|"
                      r"SOC_POINTSOFINTEREST_(PRISON|JAIL)|TAX_FNCACT_(CRIMINAL|SHERIFF|PROSECUTOR|JUDGE)|"
                      r"GUN|SHOOTING|HOMICIDE|MURDER)"),
    ("elections", r"^(ELECTION|VOTE|TAX_FNCACT_CANDIDATE|TAX_FNCACT_NOMINEE|CAMPAIGN|BALLOT|REFERENDUM)"),
    ("migration", r"^(IMMIGRATION|EPU_CATS_MIGRATION|WB_2836_MIGRATION|WB_2837_IMMIGRATION|REFUGEE|"
                  r"UNGP_REFUGEES|TAX_FNCACT_(REFUGEE|IMMIGRANT|MIGRANT|ASYLUM)|DISPLACED|"
                  r"CRISISLEX_T09_DISPLACED|BORDER)"),
    ("diplomacy", r"^(WB_2473_DIPLOMACY|NEGOTIATIONS|WB_939_NEGOTIATION|ALLIANCE|SOVEREIGNTY|SANCTIONS|"
                  r"TAX_FNCACT_(FOREIGN_MINISTER|AMBASSADOR|DIPLOMAT|ENVOY)|PEACE|SUMMIT|TREATY|"
                  r"EPU_POLICY_INTERNATIONAL|RATIFY|DIPLOMA)"),
    ("disaster", r"^(NATURAL_DISASTER|DISASTER_|CRISISLEX_O01_WEATHER|EVACUATION|WB_2166_HEALTH_EMERGENCY_PREP|"
                 r"CRISISLEX_T08_MISSING|CRISISLEX_T04_INFRASTRUCTURE|EARTHQUAKE|TSUNAMI|WILDFIRE|FLOOD|"
                 r"HURRICANE|TORNADO|VOLCAN|RESCUE|MARITIME_INCIDENT|AVIATION_INCIDENT|ENV_DROUGHT|"
                 r"POWER_OUTAGE)"),
    ("health", r"^(GENERAL_HEALTH|MEDICAL|WB_621_HEALTH|WB_635_PUBLIC_HEALTH|WB_1406_DISEASES|HEALTH_|"
               r"TAX_DISEASE|WB_2167_PANDEMICS|WB_2165_HEALTH_EMERGENCIES|EPU_CATS_HEALTHCARE|"
               r"UNGP_HEALTHCARE|WB_1350_PHARMACEUTICALS|WB_1430_MENTAL_HEALTH|EPIDEMIC|VACCIN|"
               r"WB_1427_NON_COMMUNICABLE|WB_1458_HEALTH|WB_1331_HEALTH|CRISISLEX_C03_WELLBEING_HEALTH|"
               r"SOC_POINTSOFINTEREST_HOSPITAL|DISEASE|PANDEMIC|WB_1324_EMERGENCY_MEDICAL)"),
    ("energy", r"^(ENV_OIL|ENV_GAS|ENV_NUCLEARPOWER|ENV_COAL|ENV_SOLAR|ENV_WINDPOWER|ENV_HYDRO|"
               r"WB_507_ENERGY|WB_539_OIL|WB_548_PPP_IN_OIL|WB_2299_PIPELINES|WB_525_RENEWABLE|"
               r"ECON_OILPRICE|ENERGY|FUELPRICES|ECON_GASOLINEPRICE|WB_1699_METAL_ORE_MINING|"
               r"WB_895_MINING)"),
    ("trade", r"^(WB_698_TRADE|TRADE_|TARIFF|ECON_FREETRADE|ECON_TRADE|WB_1174_WAREHOUSING|"
              r"WB_793_TRANSPORT_AND_LOGISTICS|WB_167_PORTS|EMBARGO|SUPPLY_CHAIN)"),
    ("economy_markets", r"^(ECON_|EPU_ECONOMY|TAX_ECON_PRICE|WB_442_INFLATION|WB_1104_MACRO|"
                        r"WB_471_ECONOMIC_GROWTH|WB_332_CAPITAL_MARKETS|WB_450_DEBT|WB_1920_FINANCIAL|"
                        r"WB_318_FINANCIAL|EPU_CATS_TAXES|EPU_POLICY_TAX|EPU_CATS_MONETARY|"
                        r"EPU_POLICY_INTEREST|EPU_POLICY_BUDGET|WB_713_PUBLIC_FINANCE|UNEMPLOYMENT|"
                        r"WB_2670_JOBS|WB_855_LABOR|SHORTAGE|WB_2936_GOLD|BANKRUPT|WB_1921_PRIVATE_SECTOR|"
                        r"WB_405_BUSINESS|WB_2530_BUSINESS|TAX_FNCACT_(CEO|INVESTOR)|EPU_CATS_FINANCIAL|"
                        r"WB_336_NON_BANK|WB_337_INSURANCE|WB_1281_MANUFACTURING|WB_612_HOUSING)"),
    ("climate_environment", r"^(ENV_|UNGP_CLIMATE|WB_567_CLIMATE|WB_566_ENVIRONMENT|WB_590_ECOSYSTEMS|"
                            r"POLLUTION|CLIMATE|WB_1979_NATURAL_RESOURCE|WB_525)"),
    ("tech_science", r"^(WB_133_INFORMATION_AND_COMMUNICATION|WB_652_ICT|WB_667_ICT|WB_658_ENTERPRISE|"
                     r"WB_670_ICT_SECURITY|WB_672_NETWORK|WB_2372_AUTHENTICATION|WB_286_TELECOM|"
                     r"WB_288_TELECOM|WB_290_TELECOM|TECH_|CYBER|SOC_INNOVATION|SCIENCE|SPACE|"
                     r"TAX_FNCACT_(SCIENTIST|HACKERS?|ENGINEER|ASTRONAUT)|ARTIFICIAL_INTELLIGENCE|"
                     r"WB_678_DIGITAL|SURVEILLANCE)"),
    ("entertainment", r"^(TAX_FNCACT_(SINGER|ACTOR|ACTRESS|MUSICIAN|ARTISTS?|RAPPER|COMEDIAN|FILMMAKER|"
                      r"PRODUCER|CELEBRIT|DANCER|SONGWRITER|COMPOSER|STAR|NOVELIST|CURATOR|DJ|"
                      r"BAND|POP_STAR|ENTERTAINER|DESIGNER|HOST)|ENTERTAINMENT|MOVIE|FILM|"
                      r"GEN_HOLIDAY|TOURISM|SOC_POINTSOFINTEREST_(THEATER|MUSEUM))"),
    ("human_rights", r"^(WB_2203_HUMAN_RIGHTS|UNGP_POLITICAL_FREEDOMS|DISCRIMINATION|SELF_IDENTIFIED_HUMAN|"
                     r"LGBT|UNGP_FREEDOM_FROM_DISCRIMINATION|WB_2507_HUMAN_RIGHTS|WB_2519_RESPONSES_TO_HUMAN|"
                     r"SOC_SLAVERY|WB_2511_SLAVERY|FREESPEECH|MEDIA_CENSORSHIP|GENDER|WOMEN_RIGHTS|"
                     r"RELIGION_PERSECUTION|HATE_)"),
    ("education", r"^(EDUCATION|WB_470_EDUCATION|WB_1467_EDUCATION|WB_1484_EDUCATION|WB_1497_EDUCATION|"
                  r"SOC_POINTSOFINTEREST_(SCHOOLS?|HIGH_SCHOOL|UNIVERSITY|COLLEGE)|TAX_FNCACT_(STUDENTS?|"
                  r"TEACHERS?|PROFESSOR|PRINCIPAL))"),
    ("food_agriculture", r"^(AGRICULTURE|WB_435_AGRICULTURE|FOOD_SECURITY|FAMINE|WB_1967_AGRICULTURAL|"
                         r"TAX_FNCACT_FARMERS?|HUNGER|WB_1609_FOOD)"),
    ("politics", r"^(GENERAL_GOVERNMENT|LEGISLATION|EPU_POLICY_CONGRESS|DEMOCRACY|CONSTITUTIONAL|IMPEACH|"
                 r"TAX_POLITICAL_PARTY|GOV_|APPOINTMENT|RESIGNATION|USPEC_POLITICS|EPU_POLICY_WHITE_HOUSE|"
                 r"WB_831_GOVERNANCE|VETO|TAX_FNCACT_(PRESIDENT|PRIME_MINISTER|MINISTER|SENATOR|GOVERNOR|"
                 r"MAYOR|LAWMAKERS?|POLITICIANS?|SPEAKER|SECRETARY_OF_STATE|KING|QUEEN)|EPU_POLICY_POLITICAL|"
                 r"IDEOLOGY)"),
]
TOPICS = [g for g, _ in THEME_RULES]
_COMPILED = [(g, re.compile(p)) for g, p in THEME_RULES]


def theme_group(theme: str):
    for g, rx in _COMPILED:
        if rx.match(theme):
            return g
    return None


def theme_regex_union():
    """One regex per group, for use inside Spark (F.regexp / rlike) without a Python UDF."""
    return [(g, p) for g, p in THEME_RULES]
