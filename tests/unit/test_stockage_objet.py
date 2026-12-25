from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest
from botocore.exceptions import ClientError

from src.agent.stockage_objet import ClientS3, object_name_from_url, to_media_path


def test_object_name_from_url() -> None:
    url = "http://stockage-fictif:9000/documents/images/livre/abc123def0_picture.png"
    assert object_name_from_url(url) == "images/livre/abc123def0_picture.png"


def test_object_name_from_url_unrecognized() -> None:
    # Pas de chemin objet après le bucket
    assert object_name_from_url("http://stockage-fictif:9000/documents") is None


def test_to_media_path() -> None:
    url = "http://stockage-fictif:9000/documents/images/livre/abc123def0_picture.png"
    assert to_media_path(url) == "/media/images/livre/abc123def0_picture.png"


def test_to_media_path_unrecognized_passthrough() -> None:
    # URL non reconnue : retournée telle quelle plutôt que cassée
    assert to_media_path("http://example.com/foo") == "http://example.com/foo"


# ─── Le client S3, contre un petit serveur HTTP local ─────────────────────────


@pytest.fixture()
def serveur_s3() -> Iterator[tuple[ClientS3, list[tuple[str, str, str]]]]:
    demandes: list[tuple[str, str, str]] = []

    class Serveur(BaseHTTPRequestHandler):
        def _repondre(self) -> None:
            demandes.append((self.command, self.path, self.headers.get("Authorization", "")))
            statut = {"/absent": 404, "/interdit": 403}.get(self.path, 200)
            corps = b"PNG" if self.command == "GET" else b""
            self.send_response(statut)
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)

        do_GET = do_HEAD = _repondre  # noqa: N815

        def log_message(self, *_args: object) -> None: ...

    serveur = HTTPServer(("127.0.0.1", 0), Serveur)
    Thread(target=serveur.serve_forever, daemon=True).start()
    adresse = f"127.0.0.1:{serveur.server_port}"
    yield ClientS3(adresse, access_key="lecture", secret_key="x", secure=False), demandes
    serveur.shutdown()
    serveur.server_close()


def test_l_objet_est_lu_dans_le_chemin_du_bucket_avec_la_cle_d_acces(serveur_s3) -> None:
    client, demandes = serveur_s3
    assert client.get_object("documents", "images/Le potager/a_table.png") == b"PNG"
    ((verbe, chemin, signature),) = demandes
    assert (verbe, chemin) == ("GET", "/documents/images/Le%20potager/a_table.png")
    assert "Credential=lecture/" in signature


def test_un_bucket_absent_vaut_non_et_un_refus_leve(serveur_s3) -> None:
    client, _demandes = serveur_s3
    assert client.bucket_exists("documents") is True
    assert client.bucket_exists("absent") is False
    with pytest.raises(ClientError):
        client.bucket_exists("interdit")
