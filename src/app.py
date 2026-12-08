from flask import Flask, render_template, request, flash, redirect, url_for, Response, session, g
import io
from matplotlib.figure import Figure
import pg8000
import base64
from dotenv import load_dotenv
import os

app = Flask(__name__)

load_dotenv()
app.secret_key = os.getenv("SECRET_KEY") # secret key to sign sessions
usern = os.getenv("USERN")
url = os.getenv("URL")
pas = os.getenv("PASS")
schema = "group20"

DB = None

ALL_STATS_BATTING_YEAR = ["name_common", "mlb_id", "year_id", "team_id", "pa", "g", "inn", "runs_bat", "runs_br", "runs_dp", "runs_field", "runs_infield", "runs_outfield", "runs_catcher", "runs_good_plays", "runs_defense", "runs_position", "runs_position_p", "runs_replacement", "runs_above_rep", "runs_above_avg", "runs_above_avg_off", "runs_above_avg_def", "waa", "waa_off", "waa_def", "war", "war_def", "war_off", "war_rep", "teamrpg", "opprpg", "opprppa_rep", "opprpg_rep", "pyth_exponent", "pyth_exponent_rep", "waa_win_perc", "waa_win_perc_off", "waa_win_perc_def", "waa_win_perc_rep", "ops_plus", "tob_lg", "tb_lg"]
ALL_STATS_PITCHING_YEAR = ["name_common","mlb_id","year_id","team_id","g","gs","ipouts","ipouts_start","ipouts_relief","ra","xra","xra_sprp_adj","xra_extras_adj","xra_def_pitcher","ppf","ppf_custom","xra_final","bip","bip_perc","rs_def_total","runs_above_avg","runs_above_avg_adj","runs_above_rep","rpo_replacement","gr_leverage_index_avg","war","teamrpg","opprpg","pyth_exponent","waa_win_perc","waa","waa_adj","opprpg_rep","pyth_exponent_rep","waa_win_perc_rep","war_rep","era_plus","er_lg"]
ROSTER_BUILDER_ALL_POS = ["P", "DH", "C", "1B", "2B", "3B", "SS", "LF", "CF", "RF"]

def login_db():
    global DB, pas
    if DB is not None:
        DB.close()
        DB = None
    conn_info = {"user": usern, "password": pas, "host": url, "database": "csci403"}
    try:
        DB = pg8000.connect(**conn_info)
        del conn_info
        del pas
    except BaseException as e:
        DB = None
        return False, str(e)
    stmt = "SELECT set_config('search_path', %s, false)"
    try:
        with DB.cursor() as cursor:
            cursor.execute(stmt, (schema,))
    except BaseException as e:
        return False, str(e)

    return True, None

def get_db():
    return DB.cursor()

def plot_stat(mlb_id, statname): # this method makes an image, base64 encodes it, and returns the ascii
    # needs to get the stats for the given statname for the player with mlb_id per year they played
    # also needs to get the stats for average mlb player per corresponding year (get all other players and avg their stat)
    # plot these using matplotlib->Figure, create the image, base64 encode it, and return it
    pass

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/players/search", methods=["GET", "POST"])
def players_lookup(): # finds the player, once found the page will include a link to other methods (stats per year/career)
    if request.method == "POST":
        search_term = request.form["search_term"]
        out = {} # mlb_id:name
        db = get_db()
        db.execute("SELECT DISTINCT name_common, mlb_id FROM batting WHERE name_common ILIKE %s AND pitcher = FALSE", (f"%{search_term}%",))
        result1 = db.fetchall()
        db.execute("SELECT DISTINCT name_common, mlb_id FROM pitching WHERE name_common ILIKE %s", (f"%{search_term}%",))
        result2 = db.fetchall()
        for i in result1:
            out[i[1]] = i[0]
        for i in result2:
            out[i[1]] = i[0]
        if len(out) == 0: # if the player isn't found
            flash("Player not found")
            return redirect(url_for("players_lookup"))
        return render_template("player_search.html", found=out) # will render each player found by the search including a link to view their stats
    else:
        return render_template("player_search.html", found=None)

@app.route("/players/stats/lookup/<mlb_id>")
def player_stats_lookup(mlb_id): 
    stats = [] # dictionary with stat name as key and corresponding number as value, a name and year will also need to be included, along with a career (found by collating all years' stats)
    db = get_db()
    db.execute("SELECT pitcher FROM batting WHERE mlb_id = %s", (int(mlb_id),))
    res = db.fetchone()
    result = None
    if res != None and not res[0]:
        db.execute("SELECT name_common, mlb_id, year_id, team_id, pa,g,inn,runs_bat,runs_br,runs_dp,runs_field,runs_infield,runs_outfield,runs_catcher,runs_good_plays,runs_defense,runs_position,runs_position_p,runs_replacement,runs_above_rep,runs_above_avg,runs_above_avg_off,runs_above_avg_def,waa,waa_off,waa_def,war,war_def,war_off,war_rep,teamrpg,opprpg,opprppa_rep,opprpg_rep,pyth_exponent,pyth_exponent_rep,waa_win_perc,waa_win_perc_off,waa_win_perc_def,waa_win_perc_rep,ops_plus,tob_lg,tb_lg FROM batting WHERE mlb_id = %s", (mlb_id,))
        result = db.fetchall()
        for i in range(len(result)):
            stats.append({})
            for j in range(len(ALL_STATS_BATTING_YEAR)):
                stats[i][ALL_STATS_BATTING_YEAR[j]] = result[i][j]
    else:
        db.execute("SELECT name_common,mlb_id,year_id,team_id,g,gs,ipouts,ipouts_start,ipouts_relief,ra,xra,xra_sprp_adj,xra_extras_adj,xra_def_pitcher,ppf,ppf_custom,xra_final,bip,bip_perc,rs_def_total,runs_above_avg,runs_above_avg_adj,runs_above_rep,rpo_replacement,gr_leverage_index_avg,war,teamrpg,opprpg,pyth_exponent,waa_win_perc,waa,waa_adj,opprpg_rep,pyth_exponent_rep,waa_win_perc_rep,war_rep,era_plus,er_lg FROM pitching WHERE mlb_id = %s", (mlb_id,))
        result = db.fetchall()
        for i in range(len(result)):
            stats.append({})
            for j in range(len(ALL_STATS_PITCHING_YEAR)):
                stats[i][ALL_STATS_PITCHING_YEAR[j]] = result[i][j]
    # will include a link (per year or for career) to find the most similar player
    # also include a link to visualize stats versus avg mlb player
    return render_template("player_stats.html", stats=stats)

@app.route("/players/stats/compare/<mlb_id>+<year>")
def player_stats_compare(mlb_id, year): # this method allows the user to find the most similar player for a given year or season
    stats_original = {} # will include data same as above method (for most original player)
    stats_similar = {} # same as other dict but for the similar player
    return render_template("player_compare.html", stats_original=stats_original, stats_similar=stats_similar) # include link to view stats for career of similar player

@app.route("/players/stats/visualize/<mlb_id>+<stat_name>", methods=["GET", "POST"])
def player_stats_visualize(mlb_id, statname):
    if request.method == "POST":
        stat_name = request.form["stat_name"]
        return redirect(url_for("player_stats_visualize", mlb_id=mlb_id, statname=stat_name))
    else:
        if statname == "none":
            # serve html page with the stat selection
            return render_template("player_visualize.html", img=None, mlb_id=mlb_id, statname=None)
        else:
            # serve html page with the graph
            img = plot_stat(mlb_id, statname)
            return render_template("player_visualize.html", img=img, mlb_id=mlb_id, statname=statname)

@app.route("/teams/roster/search", methods=["GET", "POST"])
def team_roster_search():
    if request.method == "POST":
        team_id = request.form["team_search_term"]
        year = request.form["year_search_term"]
        found_team_id = None # the real team_id, None if not found for given year
        # try to find the team for the given year
        db = get_db()
        db.execute("SELECT team_id, Name FROM team_reference WHERE Team_id = %s AND %s BETWEEN(First_Year, Last_Year); ", (team_id, year))
        if found_team_id == None:
            flash("Team not found, please check your search terms")
            return redirect(url_for("team_roster_search"))
        return redirect(url_for("team_roster_view", team_id=found_team_id, year=year))
    else:
        return render_template("team_search.html")

@app.route("/teams/roster/view/<team_id>+<year>")
def team_roster_view(team_id, year):
    players = {} # mlb_id:name
    # find all the players on that team for the given year
    # include link to simulate against a different team (using only the 9 highest war from the team in the year (the best players))
    db = get_db()
    db.execute("Select b.name_common, b.mlb_ID, p.name_common, p.mlb_ID, t.Team_ID FROM teamsref t JOIN batters b ON t.Team_ID = b.team_ID" \
    "JOIN pitchers p ON t.Team_ID = b.team_ID WHERE t.Team_ID = %s AND %s BETWEEN(First_Year, Last_Year)", (team_id, year))
    return render_template("team_view.html", roster=players)

@app.route("/teams/roster/builder", methods=["GET", "POST"])
def team_roster_builder():
    if "roster_builder" not in session:
        session["roster_builder"] = {"team_vals": None} # key = position, value = [mlb_id,player name,year] or key = "team_vals", value = [team_name, team_id]
        for i in ROSTER_BUILDER_ALL_POS:
            session["roster_builder"][i] = None
    if request.method == "POST":
        search_term = request.form["search_term"] # player's name
        year = request.form["year"] # year they played
        position = request.form["position"] # position we're trying to put them in
        print(search_term)
        print(year)
        print(position)
        team_name = request.form["team_name"]
        team_id = request.form["team_id"]
        mlb_id = None
        player_name = None
        db = get_db()
        if session["roster_builder"]["team_vals"] == None:
            db.execute("SELECT * FROM team_reference WHERE team_id = %s OR name = %s", (team_id, team_name))
            res = db.fetchall()
            if res or len(res) > 0:
                flash("Team name or ID already taken.")
                return redirect(url_for("team_roster_builder"))
            db.execute("INSERT INTO team_reference (franchise_id, team_id, name, first_year, last_year) VALUES (%s, %s, %s, %s, %s)", (team_id, team_id, team_name, 2026, 2026))
            session["roster_builder"]["team_vals"] = [team_name, team_id]
        if position != "P":
            db.execute("SELECT name_common, mlb_id, war FROM batting WHERE name_common ILIKE %s AND year_id = %s ORDER BY war DESC", (f"%{search_term}%", int(year)))
        else:
            db.execute("SELECT name_common, mlb_id, war FROM pitching WHERE name_common ILIKE %s AND year_id = %s ORDER BY war DESC", (f"%{search_term}%", int(year)))
        res = db.fetchall()
        if res is not None and len(res) > 0:
            mlb_id = res[0][1]
            player_name = res[0][0]
        if mlb_id == None:
            flash("Player not found.")
            return redirect(url_for("team_roster_builder"))
        session["roster_builder"][position] = [mlb_id, player_name, year]
        flash("Successfully added player!")
        return redirect(url_for("team_roster_builder"))
    else:
        return render_template("team_builder.html", roster=session["roster_builder"], not_complete=any([i is None for i in session["roster_builder"].values()]), started=any([i is not None for i in session["roster_builder"].values()]))

@app.route("/teams/roster/builder/clear")
def team_builder_clear():
    if session["roster_builder"]["team_vals"] != None and session["roster_builder"]["team_vals"][1] != None:
        db = get_db()
        db.execute("DELETE FROM team_reference WHERE team_id = %s", (session["roster_builder"]["team_vals"][1],))
    session["roster_builder"] = {"team_vals": None}
    for i in ROSTER_BUILDER_ALL_POS:
        session["roster_builder"][i] = None
    flash("Successfully cleared")
    return redirect(url_for("team_roster_builder"))

# TODO: SUM skeleton method for simulating teams playing eachother (works for either custom roster or 2 real teams)


if __name__ == "__main__":
    login_db()
    app.run()