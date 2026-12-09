# import all of the important stuff
from flask import Flask, render_template, request, flash, redirect, url_for, session
import io
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
import pg8000
import base64
from dotenv import load_dotenv
import os

# IMPORTANT: CREATE A .env IN THE BASE DIRECTORY WITH THE CORRECT INFO INSIDE OF IT (look in .example.env) OR ELSE DB WILL NOT WORK
# IMPORTANT: RUN pip install -r requirements.txt TO GET ALL NECESSARY 3rd PARTY LIBRARIES

app = Flask(__name__)

# load all the important stuff from .env
load_dotenv()
app.secret_key = os.getenv("SECRET_KEY") # secret key to sign sessions
usern = os.getenv("USERN")
url = os.getenv("URL")
pas = os.getenv("PASS")
schema = "group20"

# const. DB reference
DB = None

# reference arrays
ALL_STATS_BATTING_YEAR = ["name_common", "mlb_id", "year_id", "team_id", "pa", "g", "inn", "runs_bat", "runs_br", "runs_dp", "runs_field", "runs_infield", "runs_outfield", "runs_catcher", "runs_good_plays", "runs_defense", "runs_position", "runs_position_p", "runs_replacement", "runs_above_rep", "runs_above_avg", "runs_above_avg_off", "runs_above_avg_def", "waa", "waa_off", "waa_def", "war", "war_def", "war_off", "war_rep", "teamrpg", "opprpg", "opprppa_rep", "opprpg_rep", "pyth_exponent", "pyth_exponent_rep", "waa_win_perc", "waa_win_perc_off", "waa_win_perc_def", "waa_win_perc_rep", "ops_plus", "tob_lg", "tb_lg"]
ALL_STATS_PITCHING_YEAR = ["name_common","mlb_id","year_id","team_id","g","gs","ipouts","ipouts_start","ipouts_relief","ra","xra","xra_sprp_adj","xra_extras_adj","xra_def_pitcher","ppf","ppf_custom","xra_final","bip","bip_perc","rs_def_total","runs_above_avg","runs_above_avg_adj","runs_above_rep","rpo_replacement","gr_leverage_index_avg","war","teamrpg","opprpg","pyth_exponent","waa_win_perc","waa","waa_adj","opprpg_rep","pyth_exponent_rep","waa_win_perc_rep","war_rep","era_plus","er_lg"]
ROSTER_BUILDER_ALL_POS = ["P", "DH", "C", "1B", "2B", "3B", "SS", "LF", "CF", "RF"]

# login to the db with the credentials from .env, set DB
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

# makes it way easier to execute queries by calling this to return the cursor
def get_db():
    return DB.cursor()

def plot_stat(mlb_id, statname, name): # this method makes an image, base64 encodes it, and returns the ascii
    db = get_db()
    # complex query (gets league average stats across the chosen player's career for the chosen stat)
    db.execute("""
    WITH player_years AS 
        (SELECT 
            MIN(year_id) AS first_year, 
            MAX(year_id) AS last_year 
            FROM batting 
            WHERE mlb_id = %s) 
    SELECT year_id, AVG("""+statname+""")  
    FROM batting 
    WHERE batting.g > 0 
    GROUP BY year_id 
    HAVING 
    year_id BETWEEN (SELECT first_year FROM player_years) AND (SELECT last_year FROM player_years) 
    ORDER BY year_id ASC
    """, (mlb_id,))
    res_avg = db.fetchall()
    # get the same stat but only for the chosen player throughout their career
    db.execute("""
    SELECT year_id, """+statname+""" FROM batting WHERE mlb_id = %s ORDER BY year_id ASC 
    """, (mlb_id,))
    res_player = db.fetchall()
    # unpack the data to make graph creation easier
    avg_years = [row[0] for row in res_avg]
    avg_stats = [row[1] for row in res_avg]
    player_years = [row[0] for row in res_player]
    player_stats = [row[1] for row in res_player]
    # init. the figure
    fig = Figure(figsize=(8, 4.5))
    ax = fig.subplots()
    # plot the data for the average and the chosen player
    ax.plot(player_years, player_stats, marker="o", label=name)
    ax.plot(avg_years, avg_stats, marker="s", linestyle="--", label="League average")
    # title and axis labels
    ax.set_title(f"{statname}: {name} vs. League average")
    ax.set_xlabel("Year")
    ax.set_ylabel(statname)
    # ensure that we don't have any decimals for the axes
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    # turn grid on and add the legend
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    # we don't want to save the graph image locally every time someone calls this visualize function, put it in a buffer
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    # base64 encode the image (makes serving it to user much easier, let HTML decode the base64 and turn it to png)
    return base64.b64encode(buf.getbuffer()).decode("ascii")


# homepage
@app.route("/")
def index():
    return render_template("index.html")

# allows the user to search for a player, returns a list of all players with names similar to what they searched for
# includes a link for each of these players to see their stats
@app.route("/players/search", methods=["GET", "POST"])
def players_lookup(): 
    if request.method == "POST": # when the user searches for a player (POST request)
        search_term = request.form["search_term"]
        out = {} # mlb_id:name
        db = get_db()
        # get all players with similar names from the batting and pitching table
        db.execute("SELECT DISTINCT name_common, mlb_id FROM batting WHERE name_common ILIKE %s AND pitcher = FALSE", (f"%{search_term}%",))
        result1 = db.fetchall()
        db.execute("SELECT DISTINCT name_common, mlb_id FROM pitching WHERE name_common ILIKE %s", (f"%{search_term}%",))
        result2 = db.fetchall()
        # put the results in the out dict. if either doesn't return anything, loops won't run -> out will be empty (oh well)
        for i in result1:
            out[i[1]] = i[0]
        for i in result2:
            out[i[1]] = i[0]
        if len(out) == 0: # if out is empty, no players found, let user know and redirect them to the same page
            flash("Player not found")
            return redirect(url_for("players_lookup"))
        return render_template("player_search.html", found=out)
    else:
        return render_template("player_search.html", found=None)

# user clicks on link from HTML in above method, sends them here to view player stats
@app.route("/players/stats/lookup/<mlb_id>")
def player_stats_lookup(mlb_id): 
    stats = [] # array of dicts that include all stats, year, name, mlb_id, etc.
    db = get_db()
    # we have to see if the player is a pitcher or not
    db.execute("SELECT pitcher FROM batting WHERE mlb_id = %s", (int(mlb_id),))
    res = db.fetchone()
    result = None
    if res != None and not res[0]: # if player is batter (not pitcher)
        # get the stats
        db.execute("SELECT name_common, mlb_id, year_id, team_id, pa,g,inn,runs_bat,runs_br,runs_dp,runs_field,runs_infield,runs_outfield,runs_catcher,runs_good_plays,runs_defense,runs_position,runs_position_p,runs_replacement,runs_above_rep,runs_above_avg,runs_above_avg_off,runs_above_avg_def,waa,waa_off,waa_def,war,war_def,war_off,war_rep,teamrpg,opprpg,opprppa_rep,opprpg_rep,pyth_exponent,pyth_exponent_rep,waa_win_perc,waa_win_perc_off,waa_win_perc_def,waa_win_perc_rep,ops_plus,tob_lg,tb_lg FROM batting WHERE mlb_id = %s", (mlb_id,))
        result = db.fetchall()
        # add them to the stats array
        for i in range(len(result)):
            stats.append({})
            for j in range(len(ALL_STATS_BATTING_YEAR)):
                stats[i][ALL_STATS_BATTING_YEAR[j]] = result[i][j]
    else: # if the player is a pitcher
        # same as above
        db.execute("SELECT name_common,mlb_id,year_id,team_id,g,gs,ipouts,ipouts_start,ipouts_relief,ra,xra,xra_sprp_adj,xra_extras_adj,xra_def_pitcher,ppf,ppf_custom,xra_final,bip,bip_perc,rs_def_total,runs_above_avg,runs_above_avg_adj,runs_above_rep,rpo_replacement,gr_leverage_index_avg,war,teamrpg,opprpg,pyth_exponent,waa_win_perc,waa,waa_adj,opprpg_rep,pyth_exponent_rep,waa_win_perc_rep,war_rep,era_plus,er_lg FROM pitching WHERE mlb_id = %s", (mlb_id,))
        result = db.fetchall()
        for i in range(len(result)):
            stats.append({})
            for j in range(len(ALL_STATS_PITCHING_YEAR)):
                stats[i][ALL_STATS_PITCHING_YEAR[j]] = result[i][j]
    # includes a link to visualize a chosen stat vs mlb average (only for batters, though)
    return render_template("player_stats.html", stats=stats)

# visualizing a stat vs mlb average over career
@app.route("/players/stats/visualize/<mlb_id>+<statname>+<name_common>", methods=["GET", "POST"])
def player_stats_visualize(mlb_id, statname, name_common):
    if request.method == "POST": # ask user for which specific state they want
        stat_name = request.form["stat_name"]
        # redirect them (sends another get request, logic for that stuff is in else block)
        return redirect(url_for("player_stats_visualize", img=None, mlb_id=mlb_id, statname=stat_name, name_common=name_common))
    else:
        # first time they request this page (statname will be none as this is forced from frontend)
        if statname == "none":
            # serve html page with the stat selection
            return render_template("player_visualize.html", img=None, mlb_id=mlb_id, statname=None, name_common=name_common, all_stats=ALL_STATS_BATTING_YEAR[4:])
        else: # when they get redirected after posting whatever stat they want
            # serve html page with the graph
            img = plot_stat(mlb_id, statname, name_common)
            return render_template("player_visualize.html", img=img, mlb_id=mlb_id, statname=statname, name_common=name_common)

# search for a team throughout the years
@app.route("/teams/roster/search", methods=["GET", "POST"])
def team_roster_search():
    if request.method == "POST":
        team_id = request.form["team_search_term"]
        year = request.form["year_search_term"]
        if not year.isdigit(): # didn't feel like making this input numeric on frontend, check if valid here
            flash("Please enter a valid year.")
            return redirect(url_for("team_roster_search"))
        db = get_db()
        # try to find the team (only if they existed for the given year)
        db.execute("SELECT team_id, name FROM team_reference WHERE (team_id = %s OR name ILIKE %s) AND (%s BETWEEN first_year AND last_year)", (team_id, f"%{team_id}%", int(year)))
        res = db.fetchall()
        # oops, no result, redirect them back here
        if res is None or len(res) == 0:
            flash("No team found.")
            return redirect(url_for("team_roster_search"))
        out = {} # team_id: [team_name, year]
        for i in res:
            out[i[0]] = [i[1], int(year)]
        return render_template("team_search.html", found=out)
    else:
        return render_template("team_search.html", found=None)

# view the players (batters and pitchers for the given team in the given year)
@app.route("/teams/roster/view/<team_id>+<year>+<team_name>")
def team_roster_view(team_id, year, team_name):
    batters = {} # mlb_id:name
    pitchers = {} # mlb_id:name
    # find all the players on that team for the given year
    # include link to simulate against a different team (using only the 9 highest war from the team in the year (the best players))
    db = get_db()
    db.execute("SELECT b.name_common, b.mlb_id FROM team_reference t INNER JOIN batting b ON t.team_id = b.team_id WHERE t.team_id = %s AND b.year_id = %s", (team_id, int(year)))
    res_batters = db.fetchall()
    db.execute("SELECT p.name_common, p.mlb_id FROM team_reference t INNER JOIN pitching p on t.team_id = p.team_id WHERE t.team_id = %s AND p.year_id = %s", (team_id, int(year)))
    res_pitchers = db.fetchall()
    # oops, no players found (this really shouldn't happen, we've already verified that the team exists in the above method)
    # and the only way to get here is through a link on that page but I guess someone could just enter the link this exists under
    if res_batters is None or len(res_batters) == 0 or res_pitchers is None or len(res_pitchers) == 0:
        flash("No players found (means the query is wrong).")
        return redirect(url_for("team_roster_search"))
    for i in res_batters:
        batters[i[1]] = i[0]
    for i in res_pitchers:
        pitchers[i[1]] = i[0]
    return render_template("team_view.html", batters=batters, pitchers=pitchers, team_name=team_name, year=year, team_id=team_id)

# cool function to build a roster with historical players
@app.route("/teams/roster/builder", methods=["GET", "POST"])
def team_roster_builder():
    if "roster_builder" not in session: # if this is their first time doing this, add the dict containing the players to their session info
        session["roster_builder"] = {"team_vals": None} # key = position, value = [mlb_id,player name,year] or key = "team_vals", value = [team_name, team_id]
        for i in ROSTER_BUILDER_ALL_POS:
            session["roster_builder"][i] = None
        # above inits the roster_builder dict in session info with None (important for stuff i guess im kinda writing these comments in post)
    if request.method == "POST":
        search_term = request.form["search_term"] # player's name
        year = request.form["year"] # year they played
        position = request.form["position"] # position we're trying to put them in
        team_name = request.form["team_name"] # name of the team they set. this will always contain stuff due to a hidden input trick ;)
        team_id = request.form["team_id"] # same with this, but the id they assigned their team
        mlb_id = None
        player_name = None
        db = get_db()
        if session["roster_builder"]["team_vals"] == None: # they haven't added any players yet at all
            # make sure that they aren't trying to overwrite an existing team in the reference table
            db.execute("SELECT * FROM team_reference WHERE team_id = %s OR name = %s", (team_id, team_name))
            res = db.fetchall()
            if res or len(res) > 0:
                # they messed up, redirect them. don't add the player as punishment
                flash("Team name or ID already taken.")
                return redirect(url_for("team_roster_builder"))
            # ooh wow they followed instructions: add the info to team reference table
            db.execute("INSERT INTO team_reference (franchise_id, team_id, name, first_year, last_year) VALUES (%s, %s, %s, %s, %s)", (team_id, team_id, team_name, 2026, 2026))
            # add to session info
            session["roster_builder"]["team_vals"] = [team_name, team_id]
        if position != "P": # pitchers require us to query a diff. table, therefore separate the queries
            db.execute("SELECT name_common, mlb_id, war FROM batting WHERE name_common ILIKE %s AND year_id = %s ORDER BY war DESC", (f"%{search_term}%", int(year)))
        else:
            db.execute("SELECT name_common, mlb_id, war FROM pitching WHERE name_common ILIKE %s AND year_id = %s ORDER BY war DESC", (f"%{search_term}%", int(year)))
        res = db.fetchall()
        # doesn't matter if they're batter or pitcher as this doesn't include their stats here
        # also, sort by war, if players have the same name (or at least close) user obviously wants the best one
        if res is not None and len(res) > 0:
            mlb_id = res[0][1]
            player_name = res[0][0]
        if mlb_id == None: # didn't find the player, redirect
            flash("Player not found.")
            return redirect(url_for("team_roster_builder"))
        session["roster_builder"][position] = [mlb_id, player_name, year] # player found, add them (we will let them add duplicate players because it's funny)
        flash("Successfully added player!")
        return redirect(url_for("team_roster_builder"))
    else:
        return render_template("team_builder.html", roster=session["roster_builder"], not_complete=any([i is None for i in session["roster_builder"].values()]), started=any([i is not None for i in session["roster_builder"].values()]))

# clear the team so you can make a new one
@app.route("/teams/roster/builder/clear")
def team_builder_clear():
    if session["roster_builder"]["team_vals"] != None and session["roster_builder"]["team_vals"][1] != None: # so we don't accidentally delete the whole table lol
        db = get_db()
        # delete only the correct thing (important)
        db.execute("DELETE FROM team_reference WHERE team_id = %s", (session["roster_builder"]["team_vals"][1],))
    # reset the session info
    session["roster_builder"] = {"team_vals": None} 
    for i in ROSTER_BUILDER_ALL_POS:
        session["roster_builder"][i] = None
    flash("Successfully cleared") # alert user and redirect
    return redirect(url_for("team_roster_builder"))

# "simulates" 2 teams playing each other (sum the top 9 highest batter WAR and highest pitcher WAR: higher number = winning team)
# statistically WAR collates all of a players stats and determines how many wins it would net their team above a theoretical replacement player
# WAR = Wins Above Replacement
# It is commonly thought by MLB analysts that WAR is the best determiner of how good a player is
# of course, baseball as a sport has A LOT of variance (this is why they play 162 games in a season)
# therefore we can assume that across a bunch of matchups, the team with the higher combined WAR will be victorious
# this is a broad assumption, but technically it should be more accurate than using random numbers to see who wins (this is essentially what happens in a real baseball game anyways)
# another caveat: because our data came from baseball-reference.com, WAR is bWAR (baseball-reference's version of WAR)
# bWAR values the on-field results and preventing opposing runs more than fWAR (FanGraph's WAR) does
# in general: bWAR -> concrete, based on player's performance. fWAR -> predictive, based on player's skills
# therefore bWAR is theoretically better for this simulation than fWAR as it takes into account the other players on the team
# if your team is good, your bWAR is lower, as it takes stats into account of what your team does
# fWAR doesn't take this into account, it's just a measure of skill
# in total: as we are using bWAR, which gets limited by how good of a team you're on, the team with the higher bWAR will STATISTICALLY have the better team, and across many games player should win in the end
# this function therefore doesn't simulate a single game, it will simply return whichever team would win the MAJORITY of many theoretical games played against eachother
@app.route("/teams/roster/simulate/<source_team_id>+<year>+<source_team_name>", methods=["GET", "POST"])
def team_roster_simulator(source_team_id, year, source_team_name):
    # I really don't want to comment this method :( who really knows how it works anyways. although i know it does through my testing
    # so I won't
    if request.method == "POST":
        versus_search_term = request.form["versus_search_term"]
        versus_year_term = request.form["versus_year_term"]
        versus_team_id = None
        versus_team_name = None
        sum_war_versus = 0
        sum_war_source = 0
        if versus_search_term.lower() == "custom":
            if session["roster_builder"] == None or any([session["roster_builder"][i] == None for i in session["roster_builder"]]):
                flash("Your custom team is not yet built, do that first.")
                return redirect(url_for("team_roster_builder"))
            db = get_db()
            versus_team_id = session["roster_builder"]["team_vals"][1]
            versus_team_name = session["roster_builder"]["team_vals"][0]
            versus_year_term = 2026
            for pos in session["roster_builder"]:
                if pos != "team_vals":
                    curr_id = session["roster_builder"][pos][0]
                    curr_year = session["roster_builder"][pos][2]
                    if pos != "P":
                        db.execute("SELECT war FROM batting WHERE mlb_id = %s AND year_id = %s", (curr_id, int(curr_year)))
                        res = db.fetchall()
                        sum_war_versus += res[0][0]
                    else:
                        db.execute("SELECT war FROM pitching WHERE mlb_id = %s AND year_id = %s", (curr_id, int(curr_year)))
                        res = db.fetchall()
                        sum_war_versus += res[0][0]
        else:
            if not versus_year_term.isdigit():
                flash("Please enter a valid year.")
                return redirect(url_for("team_roster_simulator", source_team_id=source_team_id, year=year, source_team_name=source_team_name))
            db = get_db()
            # check if team exists
            db.execute("SELECT team_id, name FROM team_reference WHERE (team_id = %s OR name ILIKE %s) AND (%s BETWEEN first_year AND last_year)", (versus_search_term, f"%{versus_search_term}%", int(versus_year_term)))
            res = db.fetchall()
            if res is None or len(res) == 0:
                flash("Team not found.")
                return redirect(url_for("team_roster_simulator", source_team_id=source_team_id, year=year, source_team_name=source_team_name))
            versus_team_id = res[0][0]
            versus_team_name = res[0][1]
            # get player wars from versus team
            db.execute("SELECT b.war FROM team_reference t INNER JOIN batting b ON t.team_id = b.team_id WHERE b.year_id = %s AND t.team_id = %s ORDER BY b.war DESC", (int(versus_year_term), versus_team_id))
            res_batters = db.fetchall()
            res_batters = res_batters[:9]
            sum_war_versus_bat = sum([row[0] for row in res_batters])
            db.execute("SELECT p.war FROM team_reference t INNER JOIN pitching p ON t.team_id = p.team_id WHERE p.year_id = %s AND t.team_id = %s ORDER BY p.war DESC", (int(versus_year_term), versus_team_id))
            res_pitchers = db.fetchall()
            res_pitchers = res_pitchers[0]
            sum_war_versus_pitch = res_pitchers[0]
            sum_war_versus = sum_war_versus_bat + sum_war_versus_pitch

        db=get_db()
        # get player wars from source team
        db.execute("SELECT b.war FROM team_reference t INNER JOIN batting b ON t.team_id = b.team_id WHERE b.year_id = %s AND t.team_id = %s ORDER BY b.war DESC", (int(year), source_team_id))
        res_batters = db.fetchall()
        res_batters = res_batters[:9]
        sum_war_source_bat = sum([row[0] for row in res_batters])
        db.execute("SELECT p.war FROM team_reference t INNER JOIN pitching p ON t.team_id = p.team_id WHERE p.year_id = %s AND t.team_id = %s ORDER BY p.war DESC", (int(year), source_team_id))
        res_pitchers = db.fetchall()
        res_pitchers = res_pitchers[0]
        sum_war_source_pitch = res_pitchers[0]
        sum_war_source = sum_war_source_bat + sum_war_source_pitch

        source_info = {source_team_id: [source_team_name, year]}
        versus_info = {versus_team_id: [versus_team_name, versus_year_term]}
        return render_template("team_simulator.html", source_info=source_info, versus_info=versus_info, winner="source" if sum_war_source >= sum_war_versus else "versus", source_id=source_team_id, versus_id=versus_team_id)
    else:
        source_info = {source_team_id: [source_team_name, year]}
        return render_template("team_simulator.html", source_info=source_info, versus_info=None, winner=None, source_id=source_team_id, versus_id=None)

# run the webserver and login to the database
if __name__ == "__main__":
    login_db()
    app.run()