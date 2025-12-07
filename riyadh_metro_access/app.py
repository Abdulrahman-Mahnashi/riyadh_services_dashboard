from flask import Flask, render_template, request
import utils

app = Flask(__name__)

@app.route("/")
def index():
    # قيمة المنزلق: ?r=600
    radius = int(request.args.get("r", 500))
    map_html, stats = utils.prepare_data(
        csv_path="data/metro_stations.csv",
        radius=radius,
        dist_poi=1000
    )
    return render_template("index.html",
                           map_html=map_html,
                           stats=stats,
                           radius=radius)

if __name__ == "__main__":
    app.run(debug=True)
