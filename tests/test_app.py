import io, re, pytest
from app import create_app

@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "STORAGE": str(tmp_path), "QUOTA": 100,
                       "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "t.db")})

def post(c, url, **data):
    token = re.search(r'name="csrf" value="(\w+)"', c.get("/login").text)[1]
    return c.post(url, data={"csrf": token, **data})

def user(app, email):
    c = app.test_client()
    assert post(c, "/register", email=email, password="password123").status_code == 302
    return c

def up(c, name, body=b"hello"):
    return post(c, "/upload", files=(io.BytesIO(body), name))

def test_files_access_trash(app):
    a, b = user(app, "a@x.in"), user(app, "b@x.in")
    up(a, "../../evil.txt")
    assert "evil.txt" in a.get("/").text and "../" not in a.get("/").text
    assert a.get("/file/1").data == b"hello"
    assert b.get("/file/1").status_code == 404
    assert post(b, "/file/1/trash").status_code == 404
    post(a, "/file/1/trash")
    assert "evil.txt" in a.get("/?trash=1").text
    post(a, "/file/1/restore")
    assert "evil.txt" in a.get("/").text

def test_quota_csrf_folder(app):
    a = user(app, "a@x.in")
    up(a, "big.bin", b"x" * 101)
    assert a.get("/file/1").status_code == 404
    assert a.post("/folder", data={"name": "x"}).status_code == 400
    post(a, "/folder", name="Notes")
    assert "Notes/" in a.get("/").text
