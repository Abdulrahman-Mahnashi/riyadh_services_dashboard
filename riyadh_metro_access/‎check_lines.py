import geopandas as gpd, pathlib, sys

path = pathlib.Path("data/metro_lines.geojson")
if not path.exists():
    sys.exit("❌  لم أجد metro_lines.geojson داخل data/")

gdf = gpd.read_file(path)
print("الأعمدة:", list(gdf.columns))

if "line_color" in gdf.columns:
    print("\nأول خمسة ألوان:")
    print(gdf["line_color"].head())
else:
    print("\n⚠️ لا يوجد عمود line_color — سيولّد الكود ألوانًا تلقائيًّا.")
