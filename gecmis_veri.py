import json
import time
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from pathlib import Path


LIGLER = [
    "eng.1", "eng.2", "eng.3", "eng.4", "eng.5",
    "esp.1", "esp.2",
    "ger.1", "ger.2", "ger.3",
    "ita.1", "ita.2",
    "fra.1", "fra.2",
    "tur.1", "tur.2",
    "ned.1", "ned.2",
    "por.1", "bel.1",
    "sco.1", "sco.2",
    "aut.1", "sui.1",
    "gre.1", "den.1",
    "nor.1", "swe.1",
    "pol.1", "arg.1", "bra.1",
    "jpn.1", "aus.1", "rsa.1",
    "arg.2", "bol.1", "chi.1",
    "ecu.1", "ind.1", "ksa.1",
    "par.1", "per.1", "uru.1",
    "mex.1", "usa.1", "ven.1",
    "col.1",
    "arg.3", "crc.1", "hon.1", "gua.1"

]



GUN = 7
CIKTI = Path("mersin_gecmis.json")


def indir(lig, gun):
    tarih = gun.strftime("%Y%m%d")

    url = (
        "https://site.api.espn.com/apis/site/v2/"
        f"sports/soccer/{lig}/scoreboard"
        f"?dates={tarih}&limit=500"
    )

    req = Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urlopen(req, timeout=20) as cevap:
        return json.load(cevap)


def ayikla(veri, lig):
    maclar = []

    for m in veri.get("events", []):
        durum = m.get("status", {}).get("type", {})

        if durum.get("name") != "STATUS_FULL_TIME":
            continue

        try:
            takimlar = m["competitions"][0]["competitors"]

            ev = next(
                t for t in takimlar
                if t["homeAway"] == "home"
            )

            dep = next(
                t for t in takimlar
                if t["homeAway"] == "away"
            )

            maclar.append({
                "id": str(m["id"]),
                "lig": lig,
                "tarih": m["date"],
                "ev": ev["team"]["displayName"],
                "dep": dep["team"]["displayName"],
                "ev_id": str(ev["team"]["id"]),
                "dep_id": str(dep["team"]["id"]),
                "ev_gol": int(ev["score"]),
                "dep_gol": int(dep["score"])
            })

        except (KeyError, ValueError, TypeError,
                IndexError, StopIteration):
            continue

    return maclar


def calistir():
    bugun = datetime.now(timezone.utc).date()

    kayitlar = {}
    hatalar = []

    
    arsiv_dosya = Path("mersin_kalici_arsiv.json")
    arsiv = json.loads(
        arsiv_dosya.read_text(encoding="utf-8")
    ) if arsiv_dosya.exists() else {"maclar": []}

    lig_sayilari = {}
    for mac in arsiv["maclar"]:
        lig_kodu = mac["lig"]
        lig_sayilari[lig_kodu] = lig_sayilari.get(lig_kodu, 0) + 1

    for lig in LIGLER:
        lig_maclari = {}
        gun_sayisi = 35 if lig_sayilari.get(lig, 0) < 30 else GUN

        for i in range(1, gun_sayisi + 1):

            gun = bugun - timedelta(days=i)

            try:
                veri = indir(lig, gun)

                for mac in ayikla(veri, lig):
                    key = (lig, mac["id"])
                    lig_maclari[key] = mac
                    kayitlar[key] = mac

            except Exception as hata:
                hatalar.append((lig, str(gun)))
                print(lig, gun, "HATA:", hata)

            time.sleep(0.3)

        print(lig, "MAC:", len(lig_maclari))

    if not kayitlar:
        raise RuntimeError(
            "Hic veri alinamadi. Arsiv korundu."
        )

    if hatalar:
        print("UYARI: Kismi veri toplandi.")
        print("Hatali sorgu sayisi:", len(hatalar))

        for hata in hatalar:
            print("VERI HATASI:", hata)

    rapor = {
        "sistem": "MERSIN LAB V05",
        "kaynak": "ESPN",
        "olusturulma": datetime.now(
            timezone.utc
        ).isoformat(),
        "mac_sayisi": len(kayitlar),
        "maclar": list(kayitlar.values())
    }

    CIKTI.write_text(
        json.dumps(
            rapor,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("TOPLAM GECMIS MAC:", len(kayitlar))


if __name__ == "__main__":
    calistir()
