"""KML and KMZ coordinate tuples with spaces around commas still read as points and lines."""

import json
import zipfile

from latheport.assurance import Report
from latheport.converters import maps
from latheport.pipeline import convert

KML_NS = "http://www.opengis.net/kml/2.2"


def _kml_point_doc(coords: str) -> bytes:
    return (
        f'<kml xmlns="{KML_NS}"><Placemark><name>P</name>'
        f"<Point><coordinates>{coords}</coordinates></Point>"
        f"</Placemark></kml>"
    ).encode()


def test_unspaced_coordinates_control(tmp_path):
    src = tmp_path / "control.kml"
    src.write_bytes(_kml_point_doc("-122.0,37.0,10"))
    out = convert(src, "geojson", out_dir=tmp_path / "out", report=Report())
    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data["features"]) == 1
    assert data["features"][0]["geometry"]["coordinates"] == [-122.0, 37.0, 10.0]


def test_point_space_after_comma_matches_unspaced(tmp_path):
    unspaced = tmp_path / "unspaced.kml"
    spaced = tmp_path / "spaced.kml"
    unspaced.write_bytes(_kml_point_doc("-122.0,37.0,10"))
    spaced.write_bytes(_kml_point_doc("-122.0, 37.0, 10"))

    out_unspaced = convert(unspaced, "geojson", out_dir=tmp_path / "out_unspaced", report=Report())
    out_spaced = convert(spaced, "geojson", out_dir=tmp_path / "out_spaced", report=Report())
    assert json.loads(out_spaced.read_text(encoding="utf-8")) == json.loads(
        out_unspaced.read_text(encoding="utf-8")
    )


def test_point_spaces_before_and_around_commas_and_2d():
    m1 = maps.read_kml(_kml_point_doc(" -122.0 , 37.0 , 10 "))
    assert len(m1.points) == 1
    assert (m1.points[0].lat, m1.points[0].lon, m1.points[0].ele) == (37.0, -122.0, 10.0)

    m2 = maps.read_kml(_kml_point_doc("-122.0, 37.0"))
    assert len(m2.points) == 1
    assert (m2.points[0].lat, m2.points[0].lon, m2.points[0].ele) == (37.0, -122.0, None)

    m3 = maps.read_kml(_kml_point_doc("-122.0,\t37.0,\n  10"))
    assert len(m3.points) == 1
    assert (m3.points[0].lat, m3.points[0].lon, m3.points[0].ele) == (37.0, -122.0, 10.0)


def test_linestring_and_polygon_with_spaced_coordinates():
    kml = f"""\
<kml xmlns="{KML_NS}"><Document>
  <Placemark><name>Line</name><LineString><coordinates>
    -122.0, 37.0, 10 -122.1, 37.1, 20
  </coordinates></LineString></Placemark>
  <Placemark><name>Area</name><Polygon><outerBoundaryIs><LinearRing><coordinates>
    -122.0 , 37.0
    -122.1 , 37.0
    -122.1 , 37.1
    -122.0 , 37.0
  </coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
</Document></kml>
""".encode()
    m = maps.read_kml(kml)
    assert len(m.lines) == 2
    assert [(p.lat, p.lon, p.ele) for p in m.lines[0].segments[0]] == [
        (37.0, -122.0, 10.0),
        (37.1, -122.1, 20.0),
    ]
    assert len(m.lines[1].segments[0]) == 4
    assert [(p.lat, p.lon) for p in m.lines[1].segments[0]] == [
        (37.0, -122.0),
        (37.0, -122.1),
        (37.1, -122.1),
        (37.0, -122.0),
    ]


def test_kmz_with_spaced_coordinates(tmp_path):
    kmz = tmp_path / "spaced.kmz"
    with zipfile.ZipFile(kmz, "w") as z:
        z.writestr("doc.kml", _kml_point_doc("-122.0, 37.0, 10"))
    out = convert(kmz, "geojson", out_dir=tmp_path / "out_kmz", report=Report())
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["features"][0]["geometry"]["coordinates"] == [-122.0, 37.0, 10.0]
