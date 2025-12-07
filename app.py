from flask import Flask, request, render_template, jsonify
from flask_babel import Babel, _
import pandas as pd
import plotly.express as px
import json
import os

# -------------- إعداد التطبيق و Babel --------------
app = Flask(__name__)
app.config.update(
    BABEL_DEFAULT_LOCALE='en',
    BABEL_SUPPORTED_LOCALES=['en', 'ar']
)

# دالّة تحدد اللغة المطلوبة (تقرأ ?lang=ar مثلاً)
def select_locale():
    return request.args.get('lang', 'en')

# مرّر الدالة إلى منشئ Babel (بديل @babel.localeselector)
babel = Babel(app, locale_selector=select_locale)

# -------------- تحميل البيانات مرة واحدة --------------
DATA_FILE = os.path.join(
    'data',
    'commercial-services-by-category-sub-municipality-and-district-2024.csv'
)
df = pd.read_csv(DATA_FILE)

# -------------- دوال مساعدة --------------
def prepare_summary(top_n: int = 10):
    """ترجع أهم الفئات والبلديات الفرعية."""
    top_categories = (
        df.groupby('Commercial category')
          .size()
          .sort_values(ascending=False)
          .head(top_n)
          .to_dict()
    )
    top_munis = (
        df.groupby('Sub-municipality name')
          .size()
          .sort_values(ascending=False)
          .head(top_n)
          .to_dict()
    )
    return top_categories, top_munis


def create_bar(data_dict, x_label, y_label):
    """يبني رسم Plotly ويحوله إلى JSON لحقنه بالتيمبلت."""
    fig = px.bar(
        x=list(data_dict.keys()),
        y=list(data_dict.values()),
        labels={'x': _(x_label), 'y': _(y_label)},
        text=list(data_dict.values())
    )
    fig.update_traces(texttemplate='%{text}', textposition='outside')
    fig.update_layout(uniformtext_minsize=8, uniformtext_mode='hide')
    return json.dumps(fig, cls=px.utils.PlotlyJSONEncoder)

# -------------- المسارات --------------

@app.route("/")
def index():
    cat, muni = prepare_summary()

    charts = {
        'cat': create_bar(cat, 'Category', 'Count'),
        'muni': create_bar(muni, 'Sub-municipality', 'Count')
    }
    return render_template("index.html", charts=charts)

@app.route("/api/summary")
def api_summary():
    cat, muni = prepare_summary()
    return jsonify({"categories": cat, "municipalities": muni})

# -------------- نقطة التشغيل --------------
if __name__ == "__main__":
    # debug=True فقط أثناء التطوير
    app.run(debug=True)
