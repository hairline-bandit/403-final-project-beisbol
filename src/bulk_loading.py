import pg8000
from dotenv import load_dotenv
import os
load_dotenv()

usern = os.getenv("USERN")
url = os.getenv("URL")
pas = os.getenv("PASS")
schema = "group20"

db = None
conn_info = {"user": usern, "password": pas, "host": url, "database": "csci403"}
try:
    db = pg8000.connect(**conn_info)
    del conn_info
    del pas
except BaseException as e:
    print(str(e))
    print("one")
    exit()

stmt = "SELECT set_config('search_path', %s, false)"
try:
    with db.cursor() as cursor:
        cursor.execute(stmt, (schema,))
except BaseException as e:
    print(str(e)) 
    print("two")  
    exit()


with db.cursor() as cursor:
    cursor.execute("DROP TABLE IF EXISTS batting")
    cursor.execute("DROP TABLE IF EXISTS pitching")

    cursor.execute("SELECT * FROM testing")
    res = cursor.fetchall()

    cursor.execute("""CREATE TABLE IF NOT EXISTS batting (
    name_common TEXT,
    age INT,
    mlb_id INT,
    player_id TEXT,
    year_id INT,
    team_id TEXT,
    stint_id INT,
    lg_id TEXT,
    pa INT,
    g INT,
    inn NUMERIC,
    runs_bat NUMERIC,
    runs_br NUMERIC,
    runs_dp NUMERIC,
    runs_field NUMERIC,
    runs_infield NUMERIC,
    runs_outfield NUMERIC,
    runs_catcher NUMERIC,
    runs_good_plays NUMERIC,
    runs_defense NUMERIC,
    runs_position NUMERIC,
    runs_position_p NUMERIC,
    runs_replacement NUMERIC,
    runs_above_rep NUMERIC,
    runs_above_avg NUMERIC,
    runs_above_avg_off NUMERIC,
    runs_above_avg_def NUMERIC,
    waa NUMERIC,
    waa_off NUMERIC,
    waa_def NUMERIC,
    war NUMERIC,
    war_def NUMERIC,
    war_off NUMERIC,
    war_rep NUMERIC,
    salary NUMERIC,
    pitcher BOOLEAN,
    teamrpg NUMERIC,
    opprpg NUMERIC,
    opprppa_rep NUMERIC,
    opprpg_rep NUMERIC,
    pyth_exponent NUMERIC,
    pyth_exponent_rep NUMERIC,
    waa_win_perc NUMERIC,
    waa_win_perc_off NUMERIC,
    waa_win_perc_def NUMERIC,
    waa_win_perc_rep NUMERIC,
    ops_plus NUMERIC,
    tob_lg NUMERIC,
    tb_lg NUMERIC)
    """)

    cursor.execute("""CREATE TABLE IF NOT EXISTS pitching (
    name_common TEXT,
    age INTEGER,
    mlb_id INTEGER,
    player_id TEXT,
    year_id INT,
    team_id TEXT,
    stint_id INTEGER,
    lg_id TEXT,
    g INTEGER,
    gs INTEGER,
    ipouts INTEGER,
    ipouts_start INTEGER,
    ipouts_relief INTEGER,
    ra INTEGER,
    xra NUMERIC,
    xra_sprp_adj NUMERIC,
    xra_extras_adj NUMERIC,
    xra_def_pitcher NUMERIC,
    ppf INTEGER,
    ppf_custom INTEGER,
    xra_final NUMERIC,
    bip INTEGER,
    bip_perc NUMERIC,
    rs_def_total NUMERIC,
    runs_above_avg NUMERIC,
    runs_above_avg_adj NUMERIC,
    runs_above_rep NUMERIC,
    rpo_replacement NUMERIC,
    gr_leverage_index_avg NUMERIC,
    war NUMERIC,
    salary NUMERIC,
    teamrpg NUMERIC,
    opprpg NUMERIC,
    pyth_exponent NUMERIC,
    waa_win_perc NUMERIC,
    waa NUMERIC,
    waa_adj NUMERIC,
    opprpg_rep NUMERIC,
    pyth_exponent_rep NUMERIC,
    waa_win_perc_rep NUMERIC,
    war_rep NUMERIC,
    era_plus NUMERIC,
    er_lg NUMERIC)
    """)

