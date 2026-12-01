"""Structured jurisdiction-, subject-, and document-aware authoritative source registry."""

from dataclasses import dataclass
import re

# Tier scale (higher = stronger evidentiary authority):
# 5 = primary_official (statutes, court judgments, official stats, gazettes, parliament, regulators)
# 4 = recognised_institution (national labs, universities, UN/WHO/World Bank/IEA/IPCC, major research institutes & think tanks)
# 3 = peer_reviewed_academic (established peer-reviewed journals & repositories)
# 2 = authoritative_secondary (reputed news agencies & newspapers, preprints, encyclopedias, legal commentary)
# 1 = general_web
# 0 = low_confidence (social media, UGC, video platforms, homework aggregators, retracted papers)

PRIMARY_OFFICIAL_INDIA_DOMAINS = frozenset(
    {
        # Central executive & ministries
        "india.gov.in",
        "pmindia.gov.in",
        "cabsec.gov.in",
        "pib.gov.in",
        "mygov.in",
        "dopt.gov.in",
        "darpg.gov.in",
        "mha.gov.in",
        "lawmin.gov.in",
        "finmin.nic.in",
        "dea.gov.in",
        "mea.gov.in",
        "mod.gov.in",
        "education.gov.in",
        "mohfw.gov.in",
        "mospi.gov.in",
        "niti.gov.in",
        "ndap.niti.gov.in",
        "labour.gov.in",
        "commerce.gov.in",
        "meity.gov.in",
        "moef.gov.in",
        "powermin.gov.in",
        "mnre.gov.in",
        "indianrailways.gov.in",
        # Parliament & legislation
        "sansad.in",
        "loksabha.nic.in",
        "rajyasabha.nic.in",
        "loksabhaph.nic.in",
        "rsdebate.nic.in",
        "indiacode.nic.in",
        "legislative.gov.in",
        "egazette.gov.in",
        # Judiciary (Supreme Court + High Courts + eCourts)
        "sci.gov.in",
        "api.sci.gov.in",
        "ecourts.gov.in",
        "njdg.ecourts.gov.in",
        "judgments.ecourts.gov.in",
        "doj.gov.in",
        "delhihighcourt.nic.in",
        "bombayhighcourt.nic.in",
        "hcmadras.tn.gov.in",
        "calcuttahighcourt.gov.in",
        "allahabadhighcourt.in",
        "karnatakajudiciary.kar.nic.in",
        # Election institutions
        "eci.gov.in",
        "voters.eci.gov.in",
        "electoralsearch.eci.gov.in",
        # Jammu, Kashmir & Ladakh institutions
        "jk.gov.in",
        "jkgad.nic.in",
        "jkhome.nic.in",
        "jkrev.nic.in",
        "ceojk.nic.in",
        "jkhighcourt.nic.in",
        "ladakh.gov.in",
        # Regulators & constitutional bodies
        "rbi.org.in",
        "dbie.rbi.org.in",
        "sebi.gov.in",
        "irdai.gov.in",
        "pfrda.org.in",
        "cag.gov.in",
        "upsc.gov.in",
        "ssc.gov.in",
        "nhrc.nic.in",
        "cic.gov.in",
        "ncw.nic.in",
        "ncpcr.gov.in",
        "ugc.gov.in",
        "aicte-india.org",
        "trai.gov.in",
        "cci.gov.in",
        "fssai.gov.in",
        # Statutory, tax, social security, environment, weather, tribunals & commissions
        "uidai.gov.in",
        "epfindia.gov.in",
        "esic.gov.in",
        "gstcouncil.gov.in",
        "cbic.gov.in",
        "incometax.gov.in",
        "incometaxindia.gov.in",
        "ncrb.gov.in",
        "nha.gov.in",
        "cpcb.nic.in",
        "imd.gov.in",
        "ndma.gov.in",
        "cvc.gov.in",
        "lokpal.gov.in",
        "ncsc.nic.in",
        "ncst.nic.in",
        "ncbc.nic.in",
        "nclt.gov.in",
        "nclat.nic.in",
        "greentribunal.gov.in",
        "cat.gov.in",
        "tdsat.gov.in",
        "jkpsc.nic.in",
        "jkssb.nic.in",
        "jklegislativeassembly.nic.in",
        "jklaw.nic.in",
        "jkp.gov.in",
        "jkpolice.gov.in",
        "ladakh.nic.in",
        "leh.nic.in",
        "kargil.nic.in",
        # 28 Indian States & 8 Union Territories (portals, legislatures, High Courts, CEOs)
        "neva.gov.in",
        "maharashtra.gov.in",
        "up.gov.in",
        "tn.gov.in",
        "karnataka.gov.in",
        "kerala.gov.in",
        "gujarat.gov.in",
        "wb.gov.in",
        "rajasthan.gov.in",
        "bihar.gov.in",
        "punjab.gov.in",
        "haryana.gov.in",
        "telangana.gov.in",
        "ap.gov.in",
        "odisha.gov.in",
        "assam.gov.in",
        "mp.gov.in",
        "jharkhand.gov.in",
        "cgstate.gov.in",
        "uk.gov.in",
        "himachal.nic.in",
        "goa.gov.in",
        "sikkim.gov.in",
        "tripura.gov.in",
        "meghalaya.gov.in",
        "manipur.gov.in",
        "nagaland.gov.in",
        "arunachalpradesh.gov.in",
        "mizoram.gov.in",
        "delhi.gov.in",
        "py.gov.in",
        "chandigarh.gov.in",
        "andaman.gov.in",
        "lakshadweep.gov.in",
        "dnh.gov.in",
        "daman.nic.in",
        "ceodelhi.gov.in",
        "ceomaharashtra.gov.in",
        "ceouttarpradesh.nic.in",
        "elections.tn.gov.in",
        "hckerala.gov.in",
        "hcraj.nic.in",
        "mphc.gov.in",
        "tshc.gov.in",
        "aphc.gov.in",
        "patnahighcourt.gov.in",
        "highcourtchd.gov.in",
        "gujarathighcourt.nic.in",
        "orissahighcourt.nic.in",
        "gauhatihighcourt.gov.in",
        "jharkhandhighcourt.nic.in",
        "highcourt.cg.gov.in",
        "hphighcourt.nic.in",
        # Official statistics & open data
        "censusindia.gov.in",
        "indiabudget.gov.in",
        "data.gov.in",
    }
)

PRIMARY_OFFICIAL_US_DOMAINS = frozenset(
    {
        "usa.gov",
        "whitehouse.gov",
        "congress.gov",
        "senate.gov",
        "house.gov",
        "docs.house.gov",
        "federalregister.gov",
        "govinfo.gov",
        "regulations.gov",
        "uscode.house.gov",
        "supremecourt.gov",
        "uscourts.gov",
        "census.gov",
        "bls.gov",
        "bea.gov",
        "cbo.gov",
        "gao.gov",
        "federalreserve.gov",
        "fred.stlouisfed.org",
        "data.gov",
        "sec.gov",
        "eia.gov",
        "epa.gov",
        "fda.gov",
        "cdc.gov",
        "treasury.gov",
        "justice.gov",
        "state.gov",
        "defense.gov",
        "energy.gov",
        "usgs.gov",
        "ustr.gov",
        "ftc.gov",
    }
)

PRIMARY_OFFICIAL_UK_DOMAINS = frozenset(
    {
        "gov.uk",
        "legislation.gov.uk",
        "parliament.uk",
        "hansard.parliament.uk",
        "supremecourt.uk",
        "judiciary.uk",
        "ons.gov.uk",
        "bankofengland.co.uk",
        "nationalarchives.gov.uk",
        "obr.uk",
        "nao.org.uk",
        "electoralcommission.org.uk",
        "ukri.org",
        "ukhsa.gov.uk",
        "nice.org.uk",
    }
)

PRIMARY_OFFICIAL_FRANCE_DOMAINS = frozenset(
    {
        "gouv.fr",
        "elysee.fr",
        "gouvernement.fr",
        "assemblee-nationale.fr",
        "senat.fr",
        "legifrance.gouv.fr",
        "conseil-constitutionnel.fr",
        "conseil-etat.fr",
        "courdecassation.fr",
        "insee.fr",
        "banque-france.fr",
        "vie-publique.fr",
        "diplomatie.gouv.fr",
        "sante.gouv.fr",
        "economie.gouv.fr",
        "data.gouv.fr",
        "archives-nationales.culture.gouv.fr",
    }
)

PRIMARY_OFFICIAL_CHINA_DOMAINS = frozenset(
    {
        "gov.cn",
        "english.www.gov.cn",
        "npc.gov.cn",
        "court.gov.cn",
        "stats.gov.cn",
        "pbc.gov.cn",
        "fmprc.gov.cn",
        "mofcom.gov.cn",
        "mof.gov.cn",
        "ndrc.gov.cn",
        "miit.gov.cn",
        "moe.gov.cn",
        "nhc.gov.cn",
        "mee.gov.cn",
        "customs.gov.cn",
        "csrc.gov.cn",
        "cnsa.gov.cn",
    }
)

PRIMARY_OFFICIAL_INTL_DOMAINS = (
    PRIMARY_OFFICIAL_UK_DOMAINS
    | PRIMARY_OFFICIAL_FRANCE_DOMAINS
    | PRIMARY_OFFICIAL_CHINA_DOMAINS
    | frozenset(
        {
            "eur-lex.europa.eu",
            "ec.europa.eu",
            "eurostat.ec.europa.eu",
            "ecb.europa.eu",
            "un.org",
            "docs.un.org",
            "digitallibrary.un.org",
            "treaties.un.org",
            "legal.un.org",
            "unoda.org",
            "ohchr.org",
            "unhcr.org",
            "icj-cij.org",
            "icc-cpi.int",
            "interpol.int",
            "fatf-gafi.org",
            "echr.coe.int",
            "coe.int",
            "canada.ca",
            "parl.ca",
            "scc-csc.ca",
            "statcan.gc.ca",
            "laws-lois.justice.gc.ca",
            "bankofcanada.ca",
            "australia.gov.au",
            "aph.gov.au",
            "hcourt.gov.au",
            "abs.gov.au",
            "legislation.gov.au",
            "rba.gov.au",
            "bundesregierung.de",
            "bundestag.de",
            "bundesrat.de",
            "gesetze-im-internet.de",
            "auswaertiges-amt.de",
            "destatis.de",
            "bundesverfassungsgericht.de",
            "bundesbank.de",
            "japan.go.jp",
            "kantei.go.jp",
            "e-gov.go.jp",
            "mofa.go.jp",
            "courts.go.jp",
            "stat.go.jp",
            "boj.or.jp",
            "kremlin.ru",
            "government.ru",
            "duma.gov.ru",
            "mid.ru",
            "cbr.ru",
            "ksrf.ru",
            "bfs.admin.ch",
            "cbs.nl",
            "kostat.go.kr",
            "singstat.gov.sg",
            "stats.govt.nz",
            "ibge.gov.br",
            "statssa.gov.za",
            "cbs.gov.il",
            "stats.gov.sa",
            "fcsc.gov.ae",
            "ofv.no",
        }
    )
)

RECOGNISED_INSTITUTION_DOMAINS = frozenset(
    {
        # India research labs, institutes of eminence, universities & think tanks
        "isro.gov.in",
        "drdo.gov.in",
        "csir.res.in",
        "icmr.org.in",
        "icar.org.in",
        "dst.gov.in",
        "dbtindia.gov.in",
        "icssr.org",
        "dae.gov.in",
        "barc.gov.in",
        "iisc.ac.in",
        "iitb.ac.in",
        "iitd.ac.in",
        "iitm.ac.in",
        "iitk.ac.in",
        "iitkgp.ac.in",
        "iitr.ac.in",
        "iith.ac.in",
        "iitg.ac.in",
        "tifr.res.in",
        "ncbs.res.in",
        "jnu.ac.in",
        "du.ac.in",
        "uohyd.ac.in",
        "bhu.ac.in",
        "isical.ac.in",
        "iima.ac.in",
        "iimb.ac.in",
        "iimc.ac.in",
        "nls.ac.in",
        "nalsar.ac.in",
        "nludelhi.ac.in",
        "aiims.edu",
        "orfonline.org",
        "idsa.in",
        "cprindia.org",
        "icrier.org",
        "ncaer.org",
        "nipfp.org.in",
        # US research labs, national archives, top universities & think tanks
        "nih.gov",
        "ncbi.nlm.nih.gov",
        "pmc.ncbi.nlm.nih.gov",
        "pubmed.ncbi.nlm.nih.gov",
        "nsf.gov",
        "nasa.gov",
        "noaa.gov",
        "nist.gov",
        "nationalacademies.org",
        "loc.gov",
        "archives.gov",
        "ornl.gov",
        "llnl.gov",
        "lbl.gov",
        "anl.gov",
        "mit.edu",
        "harvard.edu",
        "stanford.edu",
        "princeton.edu",
        "yale.edu",
        "berkeley.edu",
        "caltech.edu",
        "uchicago.edu",
        "jhu.edu",
        "cmu.edu",
        "columbia.edu",
        "cornell.edu",
        "upenn.edu",
        "umich.edu",
        "ucla.edu",
        "nyu.edu",
        "duke.edu",
        "northwestern.edu",
        "georgetown.edu",
        "nber.org",
        "brookings.edu",
        "rand.org",
        "pewresearch.org",
        "cfr.org",
        "carnegieendowment.org",
        "csis.org",
        "piie.com",
        "urban.org",
        "aei.org",
        "cato.org",
        "kff.org",
        # UK universities & policy/research institutes
        "ox.ac.uk",
        "cam.ac.uk",
        "imperial.ac.uk",
        "ucl.ac.uk",
        "lse.ac.uk",
        "ed.ac.uk",
        "manchester.ac.uk",
        "kcl.ac.uk",
        "warwick.ac.uk",
        "bristol.ac.uk",
        "royalsociety.org",
        "chathamhouse.org",
        "ifs.org.uk",
        "instituteforgovernment.org.uk",
        "niesr.ac.uk",
        "rusi.org",
        "iiss.org",
        # France research institutes, universities & think tanks
        "cnrs.fr",
        "inrae.fr",
        "inserm.fr",
        "cea.fr",
        "inria.fr",
        "pasteur.fr",
        "sorbonne-universite.fr",
        "universite-paris-saclay.fr",
        "polytechnique.edu",
        "sciencespo.fr",
        "ens.psl.eu",
        "psl.eu",
        "ifri.org",
        "bruegel.org",
        "cepii.fr",
        "iddri.org",
        "iris-france.org",
        # China research academies & top universities
        "cas.cn",
        "cass.cn",
        "cae.cn",
        "tsinghua.edu.cn",
        "pku.edu.cn",
        "fudan.edu.cn",
        "sjtu.edu.cn",
        "zju.edu.cn",
        "ustc.edu.cn",
        "nju.edu.cn",
        "ruc.edu.cn",
        "whu.edu.cn",
        "hku.hk",
        "cuhk.edu.hk",
        "hkust.edu.hk",
        # Global universities, labs & international intergovernmental institutions
        "ethz.ch",
        "epfl.ch",
        "mpg.de",
        "u-tokyo.ac.jp",
        "kaist.ac.kr",
        "nus.edu.sg",
        "ntu.edu.sg",
        "isas.nus.edu.sg",
        "utoronto.ca",
        "anu.edu.au",
        "who.int",
        "unesco.org",
        "unicef.org",
        "worldbank.org",
        "imf.org",
        "wto.org",
        "oecd.org",
        "ilo.org",
        "fao.org",
        "undp.org",
        "unodc.org",
        "iaea.org",
        "wipo.int",
        "ipcc.ch",
        "iea.org",
        "theicct.org",
        "ember-climate.org",
        "ember-energy.org",
        "ourworldindata.org",
    }
)

PEER_REVIEWED_ACADEMIC_DOMAINS = frozenset(
    {
        "nature.com",
        "science.org",
        "cell.com",
        "thelancet.com",
        "bmj.com",
        "nejm.org",
        "pnas.org",
        "academic.oup.com",
        "cambridge.org",
        "link.springer.com",
        "sciencedirect.com",
        "onlinelibrary.wiley.com",
        "tandfonline.com",
        "journals.sagepub.com",
        "jstor.org",
        "europepmc.org",
        "doaj.org",
        "openalex.org",
        "crossref.org",
        "plos.org",
        "jamanetwork.com",
        "cochranelibrary.com",
        "ieee.org",
        "acm.org",
    }
)

PREPRINT_DOMAINS = frozenset(
    {"arxiv.org", "biorxiv.org", "medrxiv.org", "ssrn.com", "papers.ssrn.com", "zenodo.org"}
)

# Reputed global news wire agencies, public broadcasters, quality newspapers, encyclopedias,
# fact-checking outlets, and specialist legal/legislative commentary.
AUTHORITATIVE_SECONDARY_DOMAINS = frozenset(
    {
        # Global wire agencies
        "reuters.com",
        "apnews.com",
        "afp.com",
        "ptinews.com",
        "bloomberg.com",
        "kyodonews.net",
        "dpa-international.com",
        # India reputed media, public broadcasters & legal commentary
        "ddnews.gov.in",
        "newsonair.gov.in",
        "thehindu.com",
        "indianexpress.com",
        "business-standard.com",
        "livemint.com",
        "scroll.in",
        "prsindia.org",
        "scobserver.in",
        "livelaw.in",
        "barandbench.com",
        "altnews.in",
        "boomlive.in",
        # US / UK / France / International quality press & broadcasters
        "bbc.com",
        "bbc.co.uk",
        "ft.com",
        "economist.com",
        "nytimes.com",
        "washingtonpost.com",
        "wsj.com",
        "theguardian.com",
        "npr.org",
        "pbs.org",
        "propublica.org",
        "politico.com",
        "axios.com",
        "lemonde.fr",
        "lefigaro.fr",
        "france24.com",
        "rfi.fr",
        "dw.com",
        "spiegel.de",
        "scmp.com",
        "xinhuanet.com",
        "news.cn",
        "chinadaily.com.cn",
        "asia.nikkei.com",
        "nikkei.com",
        "japantimes.co.jp",
        "straitstimes.com",
        "abc.net.au",
        "cbc.ca",
        "theglobeandmail.com",
        "aljazeera.com",
        # Reference & fact-checking & legal guides
        "britannica.com",
        "plato.stanford.edu",
        "en.wikipedia.org",
        "smithsonianmag.com",
        "nationalgeographic.com",
        "carbonbrief.org",
        "theconversation.com",
        "statnews.com",
        "snopes.com",
        "politifact.com",
        "factcheck.org",
        "law.cornell.edu",
        "oyez.org",
    }
)

LOW_CONFIDENCE_DOMAINS = frozenset(
    {
        "youtube.com",
        "youtu.be",
        "tiktok.com",
        "instagram.com",
        "facebook.com",
        "x.com",
        "twitter.com",
        "reddit.com",
        "quora.com",
        "pinterest.com",
        "study.com",
        "coursehero.com",
        "chegg.com",
        "quizlet.com",
        "brainly.com",
        "brainyquote.com",
        "slideshare.net",
        "fandom.com",
        "medium.com",
    }
)

_PRESS_RELEASE_PUBLISHERS = frozenset({"pib.gov.in", "whitehouse.gov", "mygov.in", "elysee.fr"})

INDIA_BOOST_DOMAINS = [
    "gov.in",
    "nic.in",
    "sci.gov.in",
    "indiacode.nic.in",
    "sansad.in",
    "eci.gov.in",
    "rbi.org.in",
    "mospi.gov.in",
    "ac.in",
    "res.in",
    "orfonline.org",
    "prsindia.org",
]

US_BOOST_DOMAINS = [
    "gov",
    "supremecourt.gov",
    "congress.gov",
    "govinfo.gov",
    "federalregister.gov",
    "census.gov",
    "bls.gov",
    "nih.gov",
    "sec.gov",
    "edu",
    "brookings.edu",
    "pewresearch.org",
]

UK_BOOST_DOMAINS = [
    "gov.uk",
    "legislation.gov.uk",
    "parliament.uk",
    "ons.gov.uk",
    "ac.uk",
    "chathamhouse.org",
]

FRANCE_BOOST_DOMAINS = [
    "gouv.fr",
    "legifrance.gouv.fr",
    "insee.fr",
    "assemblee-nationale.fr",
    "senat.fr",
    "conseil-constitutionnel.fr",
    "cnrs.fr",
    "inserm.fr",
    "sciencespo.fr",
]

CHINA_BOOST_DOMAINS = [
    "gov.cn",
    "stats.gov.cn",
    "npc.gov.cn",
    "pbc.gov.cn",
    "mofcom.gov.cn",
    "fmprc.gov.cn",
    "cas.cn",
    "tsinghua.edu.cn",
    "pku.edu.cn",
    "edu.cn",
]

JK_BOOST_DOMAINS = [
    "ceojk.nic.in",
    "jk.gov.in",
    "jkgad.nic.in",
    "jkhighcourt.nic.in",
    "jkpsc.nic.in",
    "eci.gov.in",
    "sci.gov.in",
    "indiacode.nic.in",
    "egazette.gov.in",
    "mha.gov.in",
]

INDIA_STATE_UT_BOOST_DOMAINS = [
    "gov.in",
    "nic.in",
    "ecourts.gov.in",
    "indiacode.nic.in",
    "eci.gov.in",
    "neva.gov.in",
    "sci.gov.in",
    "egazette.gov.in",
    "ceodelhi.gov.in",
    "maharashtra.gov.in",
    "up.gov.in",
    "tn.gov.in",
]

UN_INTL_BOOST_DOMAINS = [
    "un.org",
    "digitallibrary.un.org",
    "treaties.un.org",
    "icj-cij.org",
    "ohchr.org",
    "unhcr.org",
    "who.int",
    "worldbank.org",
    "imf.org",
    "wto.org",
    "iaea.org",
    "oecd.org",
]

ACADEMIC_STATS_BOOST_DOMAINS = [
    "nature.com",
    "science.org",
    "thelancet.com",
    "nejm.org",
    "bmj.com",
    "nih.gov",
    "who.int",
    "worldbank.org",
    "imf.org",
    "oecd.org",
    "mospi.gov.in",
    "ourworldindata.org",
]


@dataclass(frozen=True)
class SourceClassification:
    """Structured evidentiary assessment of a retrieved source."""

    tier_rank: int
    tier_label: str
    document_type: str
    jurisdiction: str


@dataclass(frozen=True)
class ResearchContext:
    """Inferred jurisdiction, subject focus, and retrieval strategy hints for a claim."""

    jurisdictions: tuple[str, ...]
    subjects: tuple[str, ...]
    preferred_domains: list[str]
    use_academic_apis: bool
    use_biomedical_api: bool


_INDIA_PATTERN = re.compile(
    r"\b(?:india|indian|new delhi|lok sabha|rajya sabha|sansad|supreme court of india|"
    r"high court|ecourts|rbi|reserve bank of india|sebi|niti aayog|mospi|pib|isro|drdo|"
    r"icmr|csir|iisc|iit|ugc|upsc|cag|eci|election commission of india|aadhaar|"
    r"jammu|kashmir|j&k|ladakh|srinagar|article 370|bharatiya nyaya sanhita|"
    r"indian penal code|constitution of india|rupee|crore|lakh|maharashtra|karnataka|"
    r"tamil nadu|uttar pradesh|kerala|gujarat|west bengal|rajasthan|bihar|punjab|assam)\b",
    re.IGNORECASE,
)

_INDIA_STATE_PATTERN = re.compile(
    r"\b(?:andhra pradesh|arunachal pradesh|assam|bihar|chhattisgarh|goa|gujarat|"
    r"haryana|himachal pradesh|jharkhand|karnataka|kerala|madhya pradesh|maharashtra|"
    r"manipur|meghalaya|mizoram|nagaland|odisha|orissa|punjab|rajasthan|sikkim|"
    r"tamil nadu|telangana|tripura|uttar pradesh|uttarakhand|west bengal|delhi|"
    r"puducherry|pondicherry|chandigarh|andaman|nicobar|lakshadweep|dadra|nagar haveli|"
    r"daman|diu|vidhan sabha|vidhan parishad|legislative assembly|chief electoral officer|"
    r"state election commission|high court|neva)\b",
    re.IGNORECASE,
)

_US_PATTERN = re.compile(
    r"\b(?:u\.?s\.?|united states|american|washington,? d\.?c\.?|congress|senate|"
    r"house of representatives|federal register|white house|u\.?s\.? supreme court|"
    r"first amendment|second amendment|fourth amendment|fifth amendment|fourteenth amendment|"
    r"miranda|roe v\.? wade|federal reserve|bls|bureau of labor statistics|sec edgar|"
    r"u\.?s\.? census|cdc|fda|nih|epa|california|texas|new york)\b",
    re.IGNORECASE,
)

_UK_PATTERN = re.compile(
    r"\b(?:u\.?k\.?|united kingdom|british|westminster|house of commons|house of lords|"
    r"uk supreme court|ons|bank of england|nhs|london|magna carta|britain)\b",
    re.IGNORECASE,
)

_FRANCE_PATTERN = re.compile(
    r"\b(?:france|french|paris|macron|assemblee nationale|national assembly of france|"
    r"senat|elysee|legifrance|insee|banque de france|conseil constitutionnel|cnrs)\b",
    re.IGNORECASE,
)

_CHINA_PATTERN = re.compile(
    r"\b(?:china|chinese|beijing|shanghai|hong kong|prc|people's republic of china|"
    r"national people's congress|state council|pboc|people's bank of china|yuan|renminbi|"
    r"belt and road|shenzhen|cnsa|chinese academy of sciences|tsinghua)\b",
    re.IGNORECASE,
)

_JK_PATTERN = re.compile(
    r"\b(?:jammu|kashmir|j&k|ladakh|srinagar|ceojk|jkpsc|jkssb|sro|article 370|"
    r"article 35a|reorganisation act)\b",
    re.IGNORECASE,
)

_UN_INTL_PATTERN = re.compile(
    r"\b(?:united nations|u\.?n\.?|unsc|security council|general assembly|icj|"
    r"international court of justice|icc|ohchr|unhcr|unoda|treaty|convention|"
    r"world bank|imf|wto|who|unesco|ilo|iaea|interpol|oecd|fatf|european union)\b",
    re.IGNORECASE,
)

_ACADEMIC_PATTERN = re.compile(
    r"\b(?:study|studies|peer-reviewed|meta-analysis|systematic review|randomized|"
    r"clinical trial|placebo|cohort|longitudinal|published in|journal|researchers|"
    r"experiment|lifecycle|emissions|battery|battery manufacturing|vaccine|efficacy|"
    r"mortality|prevalence|genome|protein|enzyme|neuro|cancer|diabetes|climate change|"
    r"warming|photovoltaic|solar|lithium|electrification|fossil)\b",
    re.IGNORECASE,
)

_BIOMEDICAL_PATTERN = re.compile(
    r"\b(?:clinical trial|randomized|placebo|vaccine|efficacy|mortality|prevalence|"
    r"patient|patients|disease|symptom|infection|virus|bacteria|antibiotic|cancer|"
    r"diabetes|cardiovascular|stroke|hospital|therapy|drug|dosage|medicine|medical|"
    r"health|who|icmr|cdc|fda|nih|pubmed|cochrane|lancet|nejm|bmj)\b",
    re.IGNORECASE,
)

_LEGAL_PATTERN = re.compile(
    r"\b(?:supreme court|high court|court|judgment|verdict|ruling|statute|act|"
    r"legislation|parliament|bill|gazette|notification|amendment|constitution|"
    r"constitutional|article \d+|section \d+|law|legal|lawsuit|conviction|police|"
    r"electoral|election|tribunal|petition|bench)\b",
    re.IGNORECASE,
)

_ECONOMIC_PATTERN = re.compile(
    r"\b(?:gdp|inflation|cpi|unemployment|poverty|trade|tariff|export|import|"
    r"interest rate|fiscal|deficit|budget|tax|revenue|market share|oil demand|"
    r"ev sales|electric vehicle|registrations|per capita|census|workforce)\b",
    re.IGNORECASE,
)

_HISTORICAL_PATTERN = re.compile(
    r"\b(?:treaty|war|battle|century|ancient|medieval|empire|kingdom|independence|"
    r"constitution was|drafted in|signed in|founded in|historical|historians|"
    r"archival|\b1[0-8]\d{2}\b|\b19[0-8]\d\b)\b",
    re.IGNORECASE,
)


def _matches_domain_set(publisher: str, domain_set: frozenset[str]) -> bool:
    return any(publisher == d or publisher.endswith(f".{d}") for d in domain_set)


def _infer_jurisdiction(pub: str) -> str:
    if (
        pub.endswith(".in")
        or _matches_domain_set(pub, PRIMARY_OFFICIAL_INDIA_DOMAINS)
        or pub in {"aiims.edu", "orfonline.org", "idsa.in", "cprindia.org", "icrier.org", "ncaer.org", "prsindia.org", "scobserver.in", "livelaw.in", "barandbench.com", "thehindu.com", "indianexpress.com", "business-standard.com", "livemint.com", "scroll.in", "altnews.in", "boomlive.in", "ptinews.com"}
    ):
        return "india"
    if pub.endswith(".uk") or _matches_domain_set(pub, {"bbc.com", "ft.com", "theguardian.com", "economist.com", "chathamhouse.org", "rusi.org", "iiss.org", "royalsociety.org"}):
        return "uk"
    if pub.endswith(".fr") or _matches_domain_set(pub, PRIMARY_OFFICIAL_FRANCE_DOMAINS | {"polytechnique.edu", "ens.psl.eu", "psl.eu", "ifri.org", "cepii.fr", "iddri.org", "iris-france.org", "france24.com"}):
        return "france"
    if pub.endswith((".cn", ".hk")) or _matches_domain_set(pub, PRIMARY_OFFICIAL_CHINA_DOMAINS | {"xinhuanet.com", "news.cn", "chinadaily.com.cn", "scmp.com"}):
        return "china"
    if (
        pub.endswith((".gov", ".mil", ".edu"))
        or _matches_domain_set(pub, PRIMARY_OFFICIAL_US_DOMAINS)
        or pub in {"oyez.org", "law.cornell.edu", "npr.org", "pbs.org", "nytimes.com", "washingtonpost.com", "wsj.com", "brookings.edu", "rand.org", "pewresearch.org", "cfr.org", "carnegieendowment.org", "csis.org", "piie.com", "urban.org", "aei.org", "cato.org", "nber.org", "propublica.org", "apnews.com", "politico.com", "axios.com", "kff.org"}
    ):
        return "us"
    return "international"


def _is_primary_official_domain(pub: str) -> bool:
    return (
        pub.endswith((".gov.in", ".nic.in", ".gov.jk.in", ".jk.gov.in"))
        or pub.endswith((".gov", ".mil", ".gov.uk", ".gov.au", ".gc.ca", ".gouv.fr", ".gov.cn"))
        or pub.endswith(".europa.eu")
        or _matches_domain_set(pub, PRIMARY_OFFICIAL_INDIA_DOMAINS)
        or _matches_domain_set(pub, PRIMARY_OFFICIAL_US_DOMAINS)
        or _matches_domain_set(pub, PRIMARY_OFFICIAL_INTL_DOMAINS)
    )


def classify_source_context(
    publisher: str,
    *,
    url: str = "",
    title: str = "",
    snippet: str = "",
    document_type: str | None = None,
) -> SourceClassification:
    """
    Classify a retrieved source using domain authority + document-level metadata
    (distinguishing binding records from news agencies, press releases, preprints, or retractions).
    """
    pub = (publisher or "").lower().strip()
    if pub.startswith("www."):
        pub = pub[4:]
    jurisdiction = _infer_jurisdiction(pub)
    lowered_meta = f"{url} {title} {snippet}".lower()
    explicit_doc = (document_type or "").lower().strip()

    if explicit_doc == "retracted" or "retraction notice" in lowered_meta or "this article has been retracted" in lowered_meta:
        return SourceClassification(0, "low_confidence", "retracted_or_flagged", jurisdiction)

    if _matches_domain_set(pub, LOW_CONFIDENCE_DOMAINS):
        return SourceClassification(0, "low_confidence", "user_generated_or_aggregator", jurisdiction)

    if explicit_doc == "preprint" or _matches_domain_set(pub, PREPRINT_DOMAINS):
        return SourceClassification(2, "authoritative_secondary", "preprint_not_peer_reviewed", jurisdiction)

    # Check explicit secondary outlets (including public broadcasters like ddnews.gov.in)
    # BEFORE generic .gov/.gov.in suffix matching so news stories never outrank courts/statutes.
    if _matches_domain_set(pub, AUTHORITATIVE_SECONDARY_DOMAINS):
        return SourceClassification(2, "authoritative_secondary", "reference_or_reputable_press", jurisdiction)

    if _is_primary_official_domain(pub):
        if (
            _matches_domain_set(pub, _PRESS_RELEASE_PUBLISHERS)
            or any(marker in lowered_meta for marker in ("/press-release", "press release", "briefing-room", "press note"))
        ) and not any(marker in lowered_meta for marker in ("act,", "gazette", "judgment", "supreme court", "code,")):
            return SourceClassification(4, "recognised_institution", "official_announcement", jurisdiction)
        if _matches_domain_set(pub, RECOGNISED_INSTITUTION_DOMAINS):
            return SourceClassification(4, "recognised_institution", "institutional_research", jurisdiction)
        return SourceClassification(5, "primary_official", "official_record_or_data", jurisdiction)

    if _matches_domain_set(pub, RECOGNISED_INSTITUTION_DOMAINS) or pub.endswith(
        (".edu", ".ac.in", ".res.in", ".ernet.in", ".ac.uk", ".edu.cn", ".edu.hk", ".int")
    ):
        if any(marker in lowered_meta for marker in ("/news/", "/opinion/", "/blog/")):
            return SourceClassification(2, "authoritative_secondary", "institutional_commentary", jurisdiction)
        return SourceClassification(4, "recognised_institution", "institutional_research", jurisdiction)

    if _matches_domain_set(pub, PEER_REVIEWED_ACADEMIC_DOMAINS) or explicit_doc in {
        "peer_reviewed_journal",
        "systematic_review",
        "journal_article",
    }:
        doc_label = explicit_doc if explicit_doc in {"systematic_review", "peer_reviewed_journal"} else "peer_reviewed_journal"
        return SourceClassification(3, "peer_reviewed_academic", doc_label, jurisdiction)

    return SourceClassification(1, "general_web", "web_article", jurisdiction)


def classify_source_tier(
    publisher: str,
    *,
    url: str = "",
    title: str = "",
    snippet: str = "",
    document_type: str | None = None,
) -> tuple[int, str]:
    """Return (tier_rank, tier_label) preserving compatibility with search ranking callers."""
    classified = classify_source_context(
        publisher,
        url=url,
        title=title,
        snippet=snippet,
        document_type=document_type,
    )
    return classified.tier_rank, classified.tier_label


def detect_research_context(
    claim: str,
    *,
    jurisdiction_focus: str = "auto",
    source_mode: str = "multi_source",
) -> ResearchContext:
    """Detect jurisdiction priorities and subject-matter retrieval needs for a claim."""
    focus = (jurisdiction_focus or "auto").strip().lower()
    mode = (source_mode or "multi_source").strip().lower()

    jurisdictions: list[str] = []
    if focus == "india":
        jurisdictions.append("india")
    elif focus == "india_states":
        jurisdictions.extend(["india", "india_states"])
    elif focus == "jk":
        jurisdictions.extend(["india", "jk"])
    elif focus in {"us", "uk", "france", "china"}:
        jurisdictions.append(focus)
    elif focus == "un_intl":
        jurisdictions.append("international")
    else:
        if _INDIA_PATTERN.search(claim):
            jurisdictions.append("india")
        if _INDIA_STATE_PATTERN.search(claim):
            if "india" not in jurisdictions:
                jurisdictions.append("india")
            jurisdictions.append("india_states")
        if _JK_PATTERN.search(claim):
            if "india" not in jurisdictions:
                jurisdictions.append("india")
            jurisdictions.append("jk")
        if _US_PATTERN.search(claim):
            jurisdictions.append("us")
        if _UK_PATTERN.search(claim):
            jurisdictions.append("uk")
        if _FRANCE_PATTERN.search(claim):
            jurisdictions.append("france")
        if _CHINA_PATTERN.search(claim):
            jurisdictions.append("china")
        if not jurisdictions:
            jurisdictions.append("international")

    subjects: list[str] = []
    is_biomedical = bool(_BIOMEDICAL_PATTERN.search(claim))
    is_academic = bool(_ACADEMIC_PATTERN.search(claim)) or is_biomedical
    if _LEGAL_PATTERN.search(claim):
        subjects.append("legal")
    if is_biomedical:
        subjects.append("medical")
    if is_academic and "medical" not in subjects:
        subjects.append("academic")
    if _ECONOMIC_PATTERN.search(claim):
        subjects.append("economic")
    if _HISTORICAL_PATTERN.search(claim):
        subjects.append("historical")
    if not subjects:
        subjects.append("general")

    preferred_domains: list[str] = []
    if "jk" in jurisdictions:
        preferred_domains.extend(JK_BOOST_DOMAINS)
    if "india_states" in jurisdictions:
        preferred_domains.extend(INDIA_STATE_UT_BOOST_DOMAINS)
    if "india" in jurisdictions:
        preferred_domains.extend(INDIA_BOOST_DOMAINS)
    if "us" in jurisdictions:
        preferred_domains.extend(US_BOOST_DOMAINS)
    if "uk" in jurisdictions:
        preferred_domains.extend(UK_BOOST_DOMAINS)
    if "france" in jurisdictions:
        preferred_domains.extend(FRANCE_BOOST_DOMAINS)
    if "china" in jurisdictions:
        preferred_domains.extend(CHINA_BOOST_DOMAINS)
    if focus == "un_intl" or _UN_INTL_PATTERN.search(claim):
        preferred_domains.extend(UN_INTL_BOOST_DOMAINS)
    if mode == "academic_stats":
        preferred_domains.extend(ACADEMIC_STATS_BOOST_DOMAINS)
    elif mode == "primary_only" and not preferred_domains:
        preferred_domains.extend(
            [
                "gov.in",
                "nic.in",
                "gov",
                "gov.uk",
                "gouv.fr",
                "gov.cn",
                "un.org",
                "icj-cij.org",
                "who.int",
                "worldbank.org",
                "imf.org",
                "europa.eu",
            ]
        )

    deduped_domains = list(dict.fromkeys(preferred_domains))

    return ResearchContext(
        jurisdictions=tuple(jurisdictions),
        subjects=tuple(subjects),
        preferred_domains=deduped_domains,
        use_academic_apis=(mode == "academic_stats") or is_academic or "economic" in subjects,
        use_biomedical_api=is_biomedical,
    )


def score_source_relevance(
    classification: SourceClassification,
    context: ResearchContext,
    publisher: str = "",
) -> int:
    """Compute a subject- and jurisdiction-calibrated ranking score for retrieved results."""
    score = classification.tier_rank * 10
    if classification.jurisdiction in context.jurisdictions and classification.tier_rank >= 2:
        if classification.jurisdiction == "india":
            score += 8
        elif classification.jurisdiction == "us":
            score += 6
        elif classification.jurisdiction in {"uk", "france", "china"}:
            score += 5

    pub = (publisher or "").lower().strip()
    if pub.startswith("www."):
        pub = pub[4:]
    if "jk" in context.jurisdictions and any(
        k in pub for k in ("ceojk", "jk.gov", "jkgad", "jkhome", "jkrev", "jkhighcourt", "jkpsc", "jkssb", "ladakh.")
    ):
        score += 4

    if "legal" in context.subjects and classification.document_type == "official_record_or_data":
        score += 5
    if ("academic" in context.subjects or "medical" in context.subjects) and classification.tier_rank in {3, 4}:
        score += 4
    if classification.document_type == "official_announcement" and "legal" in context.subjects:
        score -= 2
    return score
