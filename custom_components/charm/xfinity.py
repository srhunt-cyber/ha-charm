"""Native Xfinity tuning and safe lineup normalization."""
from __future__ import annotations
import re
import shlex
from urllib.parse import quote

ID = re.compile(r"^[0-9]{1,24}$")
CALL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 !&+._-]{0,31}$")
ACTIVITY = "com.xfinity.cloudtvr.tenfoot/com.xfinity.common.view.LaunchActivity"


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("Invalid Xfinity ID; use original string")
    return value


def callsign(value):
    if not isinstance(value, str) or not CALL.fullmatch(value):
        raise ValueError("Invalid Xfinity call sign")
    return value


def normalize_tuning_id(value):
    parts = value.split(":")
    if len(parts) != 3 or parts[0] != "xfinity":
        raise ValueError("Expected xfinity:company_id:station_id")
    return "xfinity:" + identifier(parts[1]) + ":" + identifier(parts[2])


def tuning_id(row):
    return "xfinity:" + identifier(row["company_id"]) + ":" + identifier(row["station_id"])


def xfinity_url(row, *, apple):
    company = identifier(row["company_id"])
    station = identifier(row["station_id"])
    if apple:
        return f"xtv://watch/{company}/{station}?client=tvOS"
    call = quote(callsign(row["callsign"]), safe="")
    name = quote(str(row.get("name") or row["callsign"]), safe="")
    return f"xtv://live/{name}/{company}/{call}"


def xfinity_adb_command(row):
    return ("am start -W --activity-clear-top -a android.intent.action.VIEW "
            f"-d {shlex.quote(xfinity_url(row, apple=False))} -n {ACTIVITY}")


def _row(name, call, company, station, number=""):
    return {"name": re.sub(r"[|\r\n]", " ", str(name or call)).strip()[:64] or call,
            "callsign": callsign(call), "company_id": identifier(company),
            "station_id": identifier(station), "number": str(number)[:16]}


def import_catalog(payload):
    """Retain entitled channel metadata only, prefer HD/home over SD/TV Go."""
    channels = (payload.get("_embedded") or {}).get("channels") if isinstance(payload, dict) else None
    if not isinstance(channels, list):
        raise ValueError("Expected Xfinity channelmap _embedded.channels")
    selected = {}
    for raw in channels:
        if not isinstance(raw, dict) or raw.get("entitled") is not True:
            continue
        try:
            call = callsign(raw.get("callSign"))
            company = identifier(raw.get("companyId") or (raw.get("_links") or {}).get("branchOf/company", {}).get("href"))
            station = identifier(raw.get("stationId"))
            name = NATIONAL_NAMES.get((company, station), call)
            if name == call:
                network = raw.get("branchOf/company/callSign")
                if network and network.casefold() != call.casefold():
                    name = f"{network} ({call})"
            row = _row(name, call, company, station, raw.get("number", ""))
        except (ValueError, TypeError, AttributeError):
            continue
        rank = (not bool(raw.get("isTve")), bool(raw.get("isHD")),
                row["number"].isdigit() and int(row["number"]) >= 1000)
        key = tuning_id(row)
        if key not in selected or rank > selected[key][0]:
            selected[key] = (rank, row, raw)
    result = []
    for rank, row, raw in selected.values():
        if not raw.get("isHD"):
            hd = (raw.get("_links") or {}).get("associatedHD", {}).get("href", "")
            match = re.search(r"channel-station:([0-9]+):", hd)
            if match and "xfinity:" + row["company_id"] + ":" + match[1] in selected:
                continue
        result.append(row)
    return result


# Observed national starter IDs; availability varies by market and subscription.
NATIONAL = (
    ("ESPN", "ESPND", "7642769970651506105", "7562343238554664117"),
    ("ESPN2", "ES2HD", "7642769970651506105", "7416489042406453117"),
    ("CNN", "CNNHD", "7551018075264600105", "7485918386997917117"),
    ("Fox News", "FNCHD", "5714049700463145105", "5210984292804101117"),
    ("HLN", "HLNHD", "8431048223467924105", "8537732268987025117"),
    ("MS NOW", "MSNOW", "5064998174375437105", "5608086763860174117"),
    ("CNBC", "CNBCD", "6491592537536118105", "5299568056543870117"),
    ("Bloomberg", "BTVHD", "4888404994044613105", "5715206078150500117"),
    ("Fox Business", "FBNHD", "7615660758761926105", "6909872848166917117"),
    ("Newsmax", "NEWSM", "6480543351628142105", "7223282070151776117"),
    ("NewsNation", "NWSND", "8231130126327036105", "6613198846841552117"),
    ("BBC News", "BBCNA", "9172023819619664105", "8857468315488051117"),
    ("Weather Channel", "WEAHD", "7461624676228958105", "5249770643635361117"),
    ("Fox Weather", "FOXWX", "8615637520029897105", "7209892684862755117"),
    ("C-SPAN", "CPN1H", "6421427898916050105", "5736670400447149117"),
    ("C-SPAN 2", "CPN2D", "6421427898916050105", "9137523937840813117"),
    ("C-SPAN 3", "CPN3H", "6421427898916050105", "5864419032248349117"),
    ("FS1", "FS1HD", "5628918118244997105", "5323035767324424117"),
    ("FS2", "FS2", "8827972050046699105", "7268337432292181117"),
    ("NFL Network", "NFLHD", "5032472274863868105", "5443720364732550117"),
    ("NFL RedZone", "NFLRD", "4702498396492784105", "6659542777946434117"),
    ("NHL Network", "NHLHD", "5825178727236564105", "5667938995471868117"),
    ("NBA TV", "NBAHD", "7811769821046809105", "7071533549218763117"),
    ("MLB Network", "MLBHD", "5453095587495952105", "7743055561478185117"),
    ("Golf Channel", "GOLFD", "7547469904399748105", "4693357301618418117"),
    ("Tennis Channel", "TNND", "5272992504836762105", "6375070432210283117"),
    ("ESPNU", "ESPNU", "5604884968876724105", "7523447352612211117"),
    ("CBS Sports Network", "CBSSD", "5654718257326569105", "8122875412344703117"),
    ("Big Ten Network", "BGTCH", "7916016111854078105", "5945681434054213117"),
    ("SEC Network", "SECND", "7065457953075682105", "6467816368960877117"),
    ("ACC Network", "ACCHD", "6466348616532783105", "7679036621145325117"),
    ("A&E", "A&EHD", "6842223630374944105", "5010172417386880117"),
    ("USA Network", "USAHD", "6198908101479551105", "7739949402328730117"),
    ("TNT", "TNTHD", "5966517083150279105", "6214558277003199117"),
    ("AMC", "AMCHD", "8004546766543596105", "8803648918101843117"),
    ("FX", "FXHD", "7345767321554762105", "6499784998178236117"),
    ("FXX", "FXXHD", "6464688077787938105", "8478599394153889117"),
    ("Syfy", "SYFYD", "4940667029051783105", "7585822603131456117"),
    ("Paramount Network", "PARHD", "7314538681861287105", "9011404200930564117"),
    ("BBC America", "BBCAM", "7159950156799115105", "4783244437094585117"),
    ("Game Show Network", "GMSHW", "6421526418422963105", "7890416112109170117"),
    ("TV Land", "TVLND", "8543437118259964105", "4701002783153871117"),
    ("TBS", "TBSHD", "6937726884423880105", "6584327826228189117"),
    ("Comedy Central", "CMDYD", "6281117796995900105", "5939940014209741117"),
    ("VICE", "VICEH", "7913625805010596105", "7954842986856906117"),
    ("IFC", "IFCHD", "8822799240044474105", "5824482813790936117"),
    ("SundanceTV", "SUNHD", "5277244023965631105", "7371706276542202117"),
    ("Investigation Discovery", "IDHD", "8027895734418552105", "5806861512506059117"),
    ("Discovery Channel", "DSCHD", "5021535813287038105", "6717384590005393117"),
    ("TLC", "TLCHD", "6615637330030433105", "7238821538813702117"),
    ("Science Channel", "SCIHD", "8701205536934875105", "8438682993067842117"),
    ("Lifetime", "LIFED", "6886139786859842105", "8060483103480987117"),
    ("Lifetime Movies", "LMNHD", "7341374787306888105", "9107275332087090117"),
    ("Hallmark Channel", "HCHD", "7889068523651137105", "8810988067926727117"),
    ("Hallmark Mystery", "HMYS", "7889068523651137105", "7473737924004400117"),
    ("Hallmark Family", "HFM", "7889068523651137105", "8040482034678934117"),
    ("Great American Family", "GFAMH", "6715621136786357105", "6071583956170648117"),
    ("Bravo", "BRVOD", "5861782758316682105", "6654484118824700117"),
    ("OWN", "OWNHD", "5538810831399914105", "6898830614681376117"),
    ("Oxygen", "OXYHD", "7830015244833547105", "9120613934794489117"),
    ("E!", "E! HD", "6944445220105035105", "7730857792903196117"),
    ("Animal Planet", "ANPLD", "6959041982342423105", "6294245876404558117"),
    ("National Geographic Wild", "WILDH", "9049389469014021105", "7350014527074326117"),
    ("National Geographic", "NGCHD", "5289429020038037105", "6611392969792778117"),
    ("Smithsonian Channel", "SMTHD", "7753408411637441105", "6886009417942488117"),
    ("History", "HISHD", "8456573520636503105", "7209713543805203117"),
    ("Food Network", "FOODD", "8508532143941403105", "5529164650922796117"),
    ("Cooking Channel", "COOKD", "5687967590429447105", "9000960893082430117"),
    ("Travel Channel", "TRAVD", "7082603579644414105", "7931306549273695117"),
    ("HGTV", "HGTVD", "7324914394959750105", "7464332413401812117"),
    ("Magnolia Network", "MAGN", "5630229262392509105", "6202617846432345117"),
)
NATIONAL_NAMES = {(company, station): name for name, call, company, station in NATIONAL}


def catalog_for_settings(settings, channels=()):
    if not settings.get("xfinity_enabled"):
        return []
    rows = {tuning_id(row): row for row in (_row(*entry) for entry in NATIONAL)}
    for item in settings.get("xfinity_catalog", []):
        rows[tuning_id(item)] = item
    def key(value):
        return re.sub(r"[^a-z0-9]", "", str(value).casefold()).removesuffix("hd")
    logos = {}
    for c in channels:
        if c.get("logo"):
            for value in (c.get("name"), c.get("call_sign")):
                if value:
                    logos.setdefault(key(value), c["logo"])
    return [{**row, "number": k, "channel_number": row.get("number", ""),
             "call_sign": row["callsign"], "source": "Xfinity",
             "logo": logos.get(key(row["name"])) or logos.get(key(row["callsign"])) or
             f"https://edge.myriad-gn-xcr.xcr.comcast.net/select/logo?entityId={row['station_id']}&width=160&height=90&extent=true"}
            for k, row in rows.items()]
