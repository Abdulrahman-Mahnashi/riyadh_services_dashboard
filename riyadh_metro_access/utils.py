# utils.py  |  بسيط + يدعم تغيير نصف القطر عبر وسيط radius
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd
import folium
import osmnx as ox
from shapely.geometry import Point

CRS_WGS, CRS_UTM = "EPSG:4326", "EPSG:32637"
DATA_DIR  = Path("data")
CACHE_DIR = DATA_DIR / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _load_stations(csv_path: Path) -> gpd.GeoDataFrame:
    df = pd.read_csv(csv_path)

    # توحيد اسم العمود
    rename_map = {"Station name": "station_name", "اسم المحطة": "station_name"}
    for k, v in rename_map.items():
        if k in df.columns:
            df.rename(columns={k: v}, inplace=True)
    if "station_name" not in df.columns:
        df["station_name"] = "محطة " + df.index.astype(str)

    df[["lat", "lon"]] = df["geo_point_2d"].str.split(",", expand=True).astype(float)
    return gpd.GeoDataFrame(
        df, geometry=[Point(xy) for xy in zip(df.lon, df.lat)], crs=CRS_WGS
    ).to_crs(CRS_UTM)


def _fetch_pois_near_stations(st_wgs: gpd.GeoDataFrame, dist_m=1000):
    """مدارس + مستشفيات في دائرة dist_m حول كل محطة، مع كاش محلّي."""
    cache_file = CACHE_DIR / f"pois_near_{dist_m}m.geojson"
    if cache_file.exists():
        return gpd.read_file(cache_file)

    tags = {"amenity": ["school", "hospital"]}
    ox.settings.timeout = 45
    ox.settings.overpass_rate_limit = False

    gdfs = []
    for _, row in st_wgs.iterrows():
        try:
            gdf = ox.features_from_point(
                (row.geometry.y, row.geometry.x), tags, dist=dist_m
            )
            if not gdf.empty:
                gdfs.append(gdf)
            time.sleep(0.4)
        except Exception:
            continue

    if not gdfs:
        return gpd.GeoDataFrame(columns=["geometry"], geometry="geometry", crs=CRS_WGS)

    pois = pd.concat(gdfs, ignore_index=True)
    if "osmid" not in pois.columns:
        pois["osmid"] = pois.index
    pois = pois.drop_duplicates(subset="osmid")
    pois = gpd.GeoDataFrame(pois, geometry="geometry", crs=CRS_WGS)
    pois.to_file(cache_file, driver="GeoJSON")
    return pois


def prepare_data(csv_path="data/metro_stations.csv",
                 radius=500, dist_poi=1000):
    csv_path = Path(csv_path)

    stations = _load_stations(csv_path)
    stations["buffer"] = stations.buffer(radius)
    st_wgs = stations.to_crs(CRS_WGS)

    pois_wgs = _fetch_pois_near_stations(st_wgs, dist_m=dist_poi)
    schools   = pois_wgs[pois_wgs["amenity"] == "school"].to_crs(CRS_UTM)
    hospitals = pois_wgs[pois_wgs["amenity"] == "hospital"].to_crs(CRS_UTM)

    schools_in   = gpd.sjoin(schools,   stations.set_geometry("buffer"), predicate="intersects")
    hospitals_in = gpd.sjoin(hospitals, stations.set_geometry("buffer"), predicate="intersects")

    stats = {
        "served_schools": len(schools_in),
        "total_schools": len(schools),
        "pct_schools": round(len(schools_in)/len(schools)*100,1) if len(schools) else 0,
        "served_hospitals": len(hospitals_in),
        "total_hospitals": len(hospitals),
        "pct_hospitals": round(len(hospitals_in)/len(hospitals)*100,1) if len(hospitals) else 0,
    }

    # خريطة
    m = folium.Map(
        location=[st_wgs.geometry.y.mean(), st_wgs.geometry.x.mean()],
        zoom_start=11, tiles="cartodbpositron"
    )
    for _, r in st_wgs.iterrows():
        folium.GeoJson(
            r.buffer.__geo_interface__,
            style_function=lambda x: {"fillColor":"#3186cc","color":"#3186cc",
                                      "weight":0.4,"fillOpacity":0.15},
        ).add_to(m)
        folium.CircleMarker(
            [r.geometry.y, r.geometry.x], radius=4,
            color="red", fill=True, fill_opacity=1,
            tooltip=r["station_name"]
        ).add_to(m)

    return m._repr_html_(), stats
