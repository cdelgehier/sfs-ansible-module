from unittest.mock import MagicMock, mock_open, patch

from plugins.modules.sfs import main, parse_url

# ── Helpers ───────────────────────────────────────────────────────────────────

BASE_PARAMS = {
    "method": "put",
    "cert_verify": True,
    "local_file_path": "/tmp/mydir",
    "remote_file_name": "backup",
    "user": "testuser",
    "password": "testpass",
    "org": "myorg",
    "context": "mycontext",
    "url": "https://sfs.internal",
}


def make_module(**overrides):
    module = MagicMock()
    module.params = {**BASE_PARAMS, **overrides}
    return module


def ok_response(status_code=200, json_data=None, content=b"data"):
    r = MagicMock()
    r.ok = True
    r.status_code = status_code
    r.json.return_value = json_data or {}
    r.content = content
    return r


def error_response(status_code=500, text="Internal Server Error"):
    r = MagicMock()
    r.ok = False
    r.status_code = status_code
    r.text = text
    return r


# ── parse_url ─────────────────────────────────────────────────────────────────


def test_parse_url_https_with_path():
    scheme, netloc, path = parse_url("https://sfs.internal/api/v1")
    assert scheme == "https"
    assert netloc == "sfs.internal"
    assert path == "/api/v1"


def test_parse_url_http_with_port():
    scheme, netloc, path = parse_url("http://sfs.internal:8080/api")
    assert scheme == "http"
    assert netloc == "sfs.internal:8080"
    assert path == "/api"


def test_parse_url_no_path():
    scheme, netloc, path = parse_url("https://sfs.internal")
    assert scheme == "https"
    assert netloc == "sfs.internal"
    assert path == ""


def test_parse_url_strips_path_from_reconstructed_url():
    scheme, netloc, _ = parse_url("https://sfs.internal/ignored/path")
    assert f"{scheme}://{netloc}" == "https://sfs.internal"


# ── method: put ───────────────────────────────────────────────────────────────


@patch("plugins.modules.sfs.shutil.rmtree")
@patch("plugins.modules.sfs.shutil.make_archive")
@patch("plugins.modules.sfs.tempfile.mkdtemp", return_value="/tmp/fake")
@patch("plugins.modules.sfs.requests.post")
@patch("plugins.modules.sfs.AnsibleModule")
def test_put_success(mock_module, mock_post, _mkdtemp, _archive, _rmtree):
    module = make_module(method="put")
    mock_module.return_value = module
    mock_post.return_value = ok_response(201, {"id": "abc123"})

    with patch("builtins.open", mock_open()):
        main()

    module.exit_json.assert_called_once()
    kwargs = module.exit_json.call_args[1]
    assert kwargs["changed"] is True
    assert kwargs["code"] == 201


@patch("plugins.modules.sfs.shutil.rmtree")
@patch("plugins.modules.sfs.shutil.make_archive")
@patch("plugins.modules.sfs.tempfile.mkdtemp", return_value="/tmp/fake")
@patch("plugins.modules.sfs.requests.post")
@patch("plugins.modules.sfs.AnsibleModule")
def test_put_http_error(mock_module, mock_post, _mkdtemp, _archive, _rmtree):
    module = make_module(method="put")
    mock_module.return_value = module
    mock_post.return_value = error_response(403)

    with patch("builtins.open", mock_open()):
        main()

    module.fail_json.assert_called_once()
    assert module.fail_json.call_args[1]["code"] == 403


@patch("plugins.modules.sfs.shutil.rmtree")
@patch("plugins.modules.sfs.shutil.make_archive", side_effect=OSError("disk full"))
@patch("plugins.modules.sfs.tempfile.mkdtemp", return_value="/tmp/fake")
@patch("plugins.modules.sfs.AnsibleModule")
def test_put_archive_failure(mock_module, _mkdtemp, _archive, _rmtree):
    module = make_module(method="put")
    mock_module.return_value = module

    main()

    module.fail_json.assert_called_once()
    assert "cannot be created" in module.fail_json.call_args[1]["msg"]


@patch("plugins.modules.sfs.shutil.rmtree")
@patch("plugins.modules.sfs.shutil.make_archive")
@patch("plugins.modules.sfs.tempfile.mkdtemp", return_value="/tmp/fake")
@patch("plugins.modules.sfs.requests.post")
@patch("plugins.modules.sfs.AnsibleModule")
def test_put_zip_extension_stripped(
    mock_module, mock_post, _mkdtemp, _archive, _rmtree
):
    module = make_module(method="put", remote_file_name="backup.zip")
    mock_module.return_value = module
    mock_post.return_value = ok_response(201, {})

    with patch("builtins.open", mock_open()):
        main()

    call_url = mock_post.call_args[0][0]
    assert "backup.zip" not in call_url


@patch("plugins.modules.sfs.shutil.rmtree")
@patch("plugins.modules.sfs.shutil.make_archive")
@patch("plugins.modules.sfs.tempfile.mkdtemp", return_value="/tmp/fake")
@patch("plugins.modules.sfs.requests.post")
@patch("plugins.modules.sfs.AnsibleModule")
def test_put_default_remote_file_name(
    mock_module, mock_post, _mkdtemp, _archive, _rmtree
):
    module = make_module(method="put", remote_file_name=None)
    mock_module.return_value = module
    mock_post.return_value = ok_response(201, {})

    with patch("builtins.open", mock_open()):
        main()

    call_url = mock_post.call_args[0][0]
    assert "myorg" in call_url
    assert "mycontext" in call_url


@patch("plugins.modules.sfs.shutil.rmtree")
@patch("plugins.modules.sfs.shutil.make_archive")
@patch("plugins.modules.sfs.tempfile.mkdtemp", return_value="/tmp/fake")
@patch("plugins.modules.sfs.requests.post")
@patch("plugins.modules.sfs.AnsibleModule")
def test_put_default_local_file_path(
    mock_module, mock_post, _mkdtemp, mock_archive, _rmtree
):
    module = make_module(method="put", local_file_path=None)
    mock_module.return_value = module
    mock_post.return_value = ok_response(201, {})

    with patch("builtins.open", mock_open()):
        main()

    root_dir = mock_archive.call_args[1]["root_dir"]
    assert root_dir.endswith("/sfs")


# ── method: get ───────────────────────────────────────────────────────────────


@patch("plugins.modules.sfs.os.path.exists", return_value=True)
@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_get_success(mock_module, mock_get, _exists):
    module = make_module(method="get")
    mock_module.return_value = module
    mock_get.return_value = ok_response(200, content=b"file content")

    with patch("builtins.open", mock_open()):
        main()

    module.exit_json.assert_called_once()
    assert module.exit_json.call_args[1]["changed"] is True


@patch("plugins.modules.sfs.os.makedirs")
@patch("plugins.modules.sfs.os.path.exists", return_value=False)
@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_get_creates_missing_directory(mock_module, mock_get, _exists, mock_makedirs):
    module = make_module(method="get", local_file_path="/tmp/newdir")
    mock_module.return_value = module
    mock_get.return_value = ok_response(200, content=b"data")

    with patch("builtins.open", mock_open()):
        main()

    mock_makedirs.assert_called_once_with("/tmp/newdir")


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_get_http_error(mock_module, mock_get):
    module = make_module(method="get")
    mock_module.return_value = module
    mock_get.return_value = error_response(404, "Not Found")

    main()

    module.fail_json.assert_called_once()
    assert module.fail_json.call_args[1]["code"] == 404


@patch("plugins.modules.sfs.os.path.exists", return_value=True)
@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_get_correct_url(mock_module, mock_get, _exists):
    module = make_module(method="get", remote_file_name="myfile.zip")
    mock_module.return_value = module
    mock_get.return_value = ok_response(200, content=b"x")

    with patch("builtins.open", mock_open()):
        main()

    # .zip is stripped before building the URL
    call_url = mock_get.call_args[0][0]
    assert "/files/myorg/mycontext/myfile" in call_url


# ── method: delete ────────────────────────────────────────────────────────────


@patch("plugins.modules.sfs.requests.delete")
@patch("plugins.modules.sfs.AnsibleModule")
def test_delete_success(mock_module, mock_delete):
    module = make_module(method="delete")
    mock_module.return_value = module
    mock_delete.return_value = ok_response(200, {"deleted": True})

    main()

    module.exit_json.assert_called_once()
    assert module.exit_json.call_args[1]["changed"] is True


@patch("plugins.modules.sfs.requests.delete")
@patch("plugins.modules.sfs.AnsibleModule")
def test_delete_http_error(mock_module, mock_delete):
    module = make_module(method="delete")
    mock_module.return_value = module
    mock_delete.return_value = error_response(404)

    main()

    module.fail_json.assert_called_once()
    assert module.fail_json.call_args[1]["code"] == 404


@patch("plugins.modules.sfs.requests.delete")
@patch("plugins.modules.sfs.AnsibleModule")
def test_delete_correct_url(mock_module, mock_delete):
    module = make_module(method="delete", remote_file_name="old.zip")
    mock_module.return_value = module
    mock_delete.return_value = ok_response(200, {})

    main()

    call_url = mock_delete.call_args[0][0]
    assert "/files/myorg/mycontext/old" in call_url


# ── method: list_files ────────────────────────────────────────────────────────


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_list_files_success(mock_module, mock_get):
    module = make_module(method="list_files")
    mock_module.return_value = module
    mock_get.return_value = ok_response(
        200, {"files": [{"name": "a.zip"}, {"name": "b.zip"}]}
    )

    main()

    module.exit_json.assert_called_once()
    kwargs = module.exit_json.call_args[1]
    assert kwargs["changed"] is False
    assert "listing" in kwargs


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_list_files_http_error(mock_module, mock_get):
    module = make_module(method="list_files")
    mock_module.return_value = module
    mock_get.return_value = error_response(403)

    main()

    module.fail_json.assert_called_once()


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_list_files_correct_url(mock_module, mock_get):
    module = make_module(method="list_files")
    mock_module.return_value = module
    mock_get.return_value = ok_response(200, {"files": []})

    main()

    call_url = mock_get.call_args[0][0]
    assert "/files/myorg/mycontext" in call_url


# ── method: file_most_recent ──────────────────────────────────────────────────


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_file_most_recent_returns_latest(mock_module, mock_get):
    module = make_module(method="file_most_recent")
    mock_module.return_value = module
    files = [
        {"name": "old.zip", "date": "2023-01-01"},
        {"name": "new.zip", "date": "2023-12-31"},
        {"name": "mid.zip", "date": "2023-06-15"},
    ]
    mock_get.return_value = ok_response(200, {"files": files})

    main()

    module.exit_json.assert_called_once()
    assert module.exit_json.call_args[1]["file_most_recent"]["name"] == "new.zip"


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_file_most_recent_http_error(mock_module, mock_get):
    module = make_module(method="file_most_recent")
    mock_module.return_value = module
    mock_get.return_value = error_response(500)

    main()

    module.fail_json.assert_called_once()


# ── method: list_contexts ─────────────────────────────────────────────────────


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_list_contexts_success(mock_module, mock_get):
    module = make_module(method="list_contexts")
    mock_module.return_value = module
    mock_get.return_value = ok_response(200, {"contexts": ["ctx1", "ctx2"]})

    main()

    module.exit_json.assert_called_once()
    kwargs = module.exit_json.call_args[1]
    assert kwargs["changed"] is False
    assert "listing" in kwargs


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_list_contexts_http_error(mock_module, mock_get):
    module = make_module(method="list_contexts")
    mock_module.return_value = module
    mock_get.return_value = error_response(401)

    main()

    module.fail_json.assert_called_once()


@patch("plugins.modules.sfs.requests.get")
@patch("plugins.modules.sfs.AnsibleModule")
def test_list_contexts_correct_url(mock_module, mock_get):
    module = make_module(method="list_contexts")
    mock_module.return_value = module
    mock_get.return_value = ok_response(200, {})

    main()

    call_url = mock_get.call_args[0][0]
    assert call_url.endswith("/contexts")
