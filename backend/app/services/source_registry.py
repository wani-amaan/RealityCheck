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
        # Central executive, cabinet & core ministries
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
        "agricoop.gov.in",
        "agriwelfare.gov.in",
        "dahd.nic.in",
        "dof.gov.in",
        "civilaviation.gov.in",
        "dgca.gov.in",
        "aai.aero",
        "shipmin.gov.in",
        "texmin.nic.in",
        "mines.gov.in",
        "coal.gov.in",
        "steel.gov.in",
        "msme.gov.in",
        "heavyindustries.gov.in",
        "moes.gov.in",
        "ayush.gov.in",
        "mofpi.gov.in",
        "fert.nic.in",
        "chemicals.gov.in",
        "pharmaceuticals.gov.in",
        "rural.gov.in",
        "panchayat.gov.in",
        "mohua.gov.in",
        "tribal.gov.in",
        "socialjustice.gov.in",
        "minorityaffairs.gov.in",
        "yas.nic.in",
        "tourism.gov.in",
        "indiaculture.gov.in",
        "jalshakti-dowr.gov.in",
        "jalshakti-ddws.gov.in",
        "cwc.gov.in",
        "dot.gov.in",
        "mib.gov.in",
        "consumeraffairs.nic.in",
        "dfpd.gov.in",
        "wcd.nic.in",
        "dpe.gov.in",
        "dipam.gov.in",
        "dpiit.gov.in",
        "dgft.gov.in",
        "mca.gov.in",
        "gem.gov.in",
        # Parliament & legislation
        "sansad.in",
        "loksabha.nic.in",
        "rajyasabha.nic.in",
        "loksabhaph.nic.in",
        "rsdebate.nic.in",
        "indiacode.nic.in",
        "legislative.gov.in",
        "egazette.gov.in",
        "lawcommissionofindia.nic.in",
        # Judiciary (Supreme Court + High Courts + eCourts + Tribunals)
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
        "highcourt.tripura.gov.in",
        "hcmimphal.nic.in",
        "meghalayahighcourt.nic.in",
        "hcs.gov.in",
        "highcourtofuttarakhand.gov.in",
        "nclt.gov.in",
        "nclat.nic.in",
        "greentribunal.gov.in",
        "cat.gov.in",
        "tdsat.gov.in",
        # Election institutions
        "eci.gov.in",
        "voters.eci.gov.in",
        "electoralsearch.eci.gov.in",
        "ceodelhi.gov.in",
        "ceomaharashtra.gov.in",
        "ceouttarpradesh.nic.in",
        "elections.tn.gov.in",
        "ceokarnataka.kar.nic.in",
        "ceowestbengal.nic.in",
        "ceobihar.nic.in",
        "ceo.kerala.gov.in",
        "ceo.gujarat.gov.in",
        "ceorajasthan.nic.in",
        "ceomadhyapradesh.nic.in",
        "ceotelangana.nic.in",
        "ceoandhra.nic.in",
        "ceopunjab.gov.in",
        "ceoharyana.gov.in",
        "ceoassam.nic.in",
        "ceoorissa.nic.in",
        "ceojharkhand.nic.in",
        "ceochhattisgarh.nic.in",
        "ceo.uk.gov.in",
        "ceohimachal.nic.in",
        # Jammu, Kashmir & Ladakh institutions
        "jk.gov.in",
        "jkgad.nic.in",
        "jkhome.nic.in",
        "jkrev.nic.in",
        "ceojk.nic.in",
        "jkhighcourt.nic.in",
        "jkpsc.nic.in",
        "jkssb.nic.in",
        "jklegislativeassembly.nic.in",
        "jklaw.nic.in",
        "jkp.gov.in",
        "jkpolice.gov.in",
        "ladakh.gov.in",
        "ladakh.nic.in",
        "leh.nic.in",
        "kargil.nic.in",
        # Regulators, financial authorities, constitutional bodies & agencies
        "rbi.org.in",
        "dbie.rbi.org.in",
        "sebi.gov.in",
        "irdai.gov.in",
        "pfrda.org.in",
        "ibbi.gov.in",
        "npci.org.in",
        "cag.gov.in",
        "upsc.gov.in",
        "ssc.gov.in",
        "nhrc.nic.in",
        "cic.gov.in",
        "ncw.nic.in",
        "ncpcr.gov.in",
        "ncsc.nic.in",
        "ncst.nic.in",
        "ncbc.nic.in",
        "cvc.gov.in",
        "lokpal.gov.in",
        "ugc.gov.in",
        "aicte-india.org",
        "trai.gov.in",
        "cci.gov.in",
        "fssai.gov.in",
        "cdsco.gov.in",
        "bis.gov.in",
        "ipindia.gov.in",
        "cea.nic.in",
        "cercind.gov.in",
        "pnrgb.gov.in",
        "nabard.org",
        "sidbi.in",
        "uidai.gov.in",
        "epfindia.gov.in",
        "esic.gov.in",
        "gstcouncil.gov.in",
        "gst.gov.in",
        "cbic.gov.in",
        "icegate.gov.in",
        "incometax.gov.in",
        "incometaxindia.gov.in",
        "ncrb.gov.in",
        "nha.gov.in",
        "nhm.gov.in",
        "abdm.gov.in",
        "cpcb.nic.in",
        "imd.gov.in",
        "ndma.gov.in",
        "cbi.gov.in",
        "nia.gov.in",
        "sfio.nic.in",
        "enforcementdirectorate.gov.in",
        # 28 Indian States & 8 Union Territories (portals & legislatures)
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
        "crsreports.congress.gov",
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
        "omb.gov",
        "opm.gov",
        "gsa.gov",
        "federalreserve.gov",
        "fred.stlouisfed.org",
        "newyorkfed.org",
        "chicagofed.org",
        "frbsf.org",
        "atlantafed.org",
        "dallasfed.org",
        "kansascityfed.org",
        "philadelphiafed.org",
        "richmondfed.org",
        "clevelandfed.org",
        "bostonfed.org",
        "minneapolisfed.org",
        "data.gov",
        "sec.gov",
        "cftc.gov",
        "fdic.gov",
        "occ.treas.gov",
        "consumerfinance.gov",
        "fec.gov",
        "fcc.gov",
        "ftc.gov",
        "nlrb.gov",
        "eeoc.gov",
        "sba.gov",
        "eia.gov",
        "epa.gov",
        "ferc.gov",
        "nrc.gov",
        "fda.gov",
        "cdc.gov",
        "hhs.gov",
        "cms.gov",
        "ahrq.gov",
        "hrsa.gov",
        "samhsa.gov",
        "treasury.gov",
        "irs.gov",
        "ssa.gov",
        "justice.gov",
        "fbi.gov",
        "bjs.ojp.gov",
        "ojp.gov",
        "state.gov",
        "defense.gov",
        "dhs.gov",
        "cbp.gov",
        "uscis.gov",
        "fema.gov",
        "energy.gov",
        "doi.gov",
        "usgs.gov",
        "usda.gov",
        "commerce.gov",
        "ustr.gov",
        "uspto.gov",
        "copyright.gov",
        "dol.gov",
        "osha.gov",
        "dot.gov",
        "faa.gov",
        "nhtsa.gov",
        "ntsb.gov",
        "ed.gov",
        "nces.ed.gov",
        "hud.gov",
        "va.gov",
        "cisa.gov",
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
        "statisticsauthority.gov.uk",
        "bankofengland.co.uk",
        "nationalarchives.gov.uk",
        "obr.uk",
        "nao.org.uk",
        "electoralcommission.org.uk",
        "ukri.org",
        "ukhsa.gov.uk",
        "nice.org.uk",
        "mhra.gov.uk",
        "nhs.uk",
        "england.nhs.uk",
        "fca.org.uk",
        "cma.gov.uk",
        "ofcom.org.uk",
        "ofgem.gov.uk",
        "ico.org.uk",
        "hse.gov.uk",
        "metoffice.gov.uk",
        "companieshouse.gov.uk",
        "justice.gov.uk",
        "homeoffice.gov.uk",
        "cabinetoffice.gov.uk",
        "hmrc.gov.uk",
        "gov.scot",
        "parliament.scot",
        "gov.wales",
        "senedd.wales",
        "nidirect.gov.uk",
        "niassembly.gov.uk",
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
        "courdescomptes.fr",
        "insee.fr",
        "banque-france.fr",
        "acpr.banque-france.fr",
        "amf-france.org",
        "autoritedelaconcurrence.fr",
        "cnil.fr",
        "arcom.fr",
        "arcep.fr",
        "has-sante.fr",
        "ansm.sante.fr",
        "ademe.fr",
        "meteofrance.fr",
        "defenseurdesdroits.fr",
        "vie-publique.fr",
        "diplomatie.gouv.fr",
        "sante.gouv.fr",
        "economie.gouv.fr",
        "interieur.gouv.fr",
        "justice.gouv.fr",
        "education.gouv.fr",
        "travail-emploi.gouv.fr",
        "ecologie.gouv.fr",
        "agriculture.gouv.fr",
        "culture.gouv.fr",
        "defense.gouv.fr",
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
        "spp.gov.cn",
        "stats.gov.cn",
        "pbc.gov.cn",
        "fmprc.gov.cn",
        "mfa.gov.cn",
        "mod.gov.cn",
        "mofcom.gov.cn",
        "mof.gov.cn",
        "ndrc.gov.cn",
        "miit.gov.cn",
        "most.gov.cn",
        "moe.gov.cn",
        "nhc.gov.cn",
        "mee.gov.cn",
        "mnr.gov.cn",
        "mot.gov.cn",
        "moa.gov.cn",
        "mohrss.gov.cn",
        "mps.gov.cn",
        "moj.gov.cn",
        "mct.gov.cn",
        "customs.gov.cn",
        "chinatax.gov.cn",
        "samr.gov.cn",
        "safe.gov.cn",
        "cac.gov.cn",
        "cma.gov.cn",
        "nea.gov.cn",
        "csrc.gov.cn",
        "cnsa.gov.cn",
        "gov.hk",
        "censtatd.gov.hk",
        "hkma.gov.hk",
        "sfc.hk",
    }
)

PRIMARY_OFFICIAL_INTL_DOMAINS = (
    PRIMARY_OFFICIAL_UK_DOMAINS
    | PRIMARY_OFFICIAL_FRANCE_DOMAINS
    | PRIMARY_OFFICIAL_CHINA_DOMAINS
    | frozenset(
        {
            # European Union institutions, courts & technical agencies
            "eur-lex.europa.eu",
            "ec.europa.eu",
            "eurostat.ec.europa.eu",
            "ecb.europa.eu",
            "europarl.europa.eu",
            "consilium.europa.eu",
            "curia.europa.eu",
            "eca.europa.eu",
            "ema.europa.eu",
            "efsa.europa.eu",
            "eea.europa.eu",
            "enisa.europa.eu",
            "esma.europa.eu",
            "eba.europa.eu",
            "eiopa.europa.eu",
            "frontex.europa.eu",
            "europol.europa.eu",
            "ombudsman.europa.eu",
            # United Nations, international courts, treaties & multilateral bodies
            "un.org",
            "docs.un.org",
            "digitallibrary.un.org",
            "treaties.un.org",
            "legal.un.org",
            "unoda.org",
            "ohchr.org",
            "unhcr.org",
            "unctad.org",
            "unido.org",
            "icj-cij.org",
            "icc-cpi.int",
            "pca-cpa.org",
            "itlos.org",
            "interpol.int",
            "fatf-gafi.org",
            "itu.int",
            "icao.int",
            "imo.org",
            "upu.int",
            "opcw.org",
            "ctbto.org",
            "icrc.org",
            "ifrc.org",
            "echr.coe.int",
            "coe.int",
            # Canada, Australia, New Zealand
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
            "beehive.govt.nz",
            "parliament.nz",
            "stats.govt.nz",
            "rbnz.govt.nz",
            # Germany, Italy, Spain, Portugal, Switzerland, Benelux, Nordics, Austria, Ireland, Poland
            "bundesregierung.de",
            "bundestag.de",
            "bundesrat.de",
            "gesetze-im-internet.de",
            "auswaertiges-amt.de",
            "destatis.de",
            "bundesverfassungsgericht.de",
            "bundesbank.de",
            "governo.it",
            "parlamento.it",
            "istat.it",
            "bancaditalia.it",
            "lamoncloa.gob.es",
            "congreso.es",
            "ine.es",
            "bde.es",
            "portugal.gov.pt",
            "ine.pt",
            "bportugal.pt",
            "admin.ch",
            "parlament.ch",
            "bfs.admin.ch",
            "snb.ch",
            "belgium.be",
            "overheid.nl",
            "rijksoverheid.nl",
            "cbs.nl",
            "government.se",
            "riksdagen.se",
            "scb.se",
            "riksbank.se",
            "regjeringen.no",
            "ofv.no",
            "ssb.no",
            "norges-bank.no",
            "stm.dk",
            "ft.dk",
            "dst.dk",
            "nationalbanken.dk",
            "valtioneuvosto.fi",
            "eduskunta.fi",
            "stat.fi",
            "suomenpankki.fi",
            "bundeskanzleramt.gv.at",
            "statistik.at",
            "oenb.at",
            "gov.ie",
            "oireachtas.ie",
            "cso.ie",
            "centralbank.ie",
            "gov.pl",
            "sejm.gov.pl",
            "stat.gov.pl",
            "nbp.pl",
            # Japan, South Korea, Singapore, Southeast Asia
            "japan.go.jp",
            "kantei.go.jp",
            "e-gov.go.jp",
            "mofa.go.jp",
            "courts.go.jp",
            "stat.go.jp",
            "boj.or.jp",
            "korea.kr",
            "assembly.go.kr",
            "kostat.go.kr",
            "bok.or.kr",
            "gov.sg",
            "parliament.gov.sg",
            "singstat.gov.sg",
            "mas.gov.sg",
            "gov.my",
            "dosm.gov.my",
            "bnm.gov.my",
            "go.id",
            "bps.go.id",
            "bi.go.id",
            "thaigov.go.th",
            "bot.or.th",
            "gov.vn",
            "gso.gov.vn",
            "gov.ph",
            "psa.gov.ph",
            "bsp.gov.ph",
            # Russia, Latin America, Middle East & Africa
            "kremlin.ru",
            "government.ru",
            "duma.gov.ru",
            "mid.ru",
            "cbr.ru",
            "ksrf.ru",
            "gov.br",
            "planalto.gov.br",
            "ibge.gov.br",
            "stf.jus.br",
            "bcb.gov.br",
            "gob.mx",
            "inegi.org.mx",
            "banxico.org.mx",
            "gob.cl",
            "bcn.cl",
            "ine.cl",
            "bcentral.cl",
            "casarosada.gob.ar",
            "indec.gob.ar",
            "bcra.gob.ar",
            "dane.gov.co",
            "banrep.gov.co",
            "gov.za",
            "parliament.gov.za",
            "statssa.gov.za",
            "resbank.co.za",
            "gov.ng",
            "nigerianstat.gov.ng",
            "cbn.gov.ng",
            "mygov.go.ke",
            "knbs.or.ke",
            "centralbank.go.ke",
            "sis.gov.eg",
            "capmas.gov.eg",
            "cbe.org.eg",
            "gov.il",
            "knesset.gov.il",
            "cbs.gov.il",
            "boi.org.il",
            "tccb.gov.tr",
            "tbmm.gov.tr",
            "tuik.gov.tr",
            "tcmb.gov.tr",
            "my.gov.sa",
            "stats.gov.sa",
            "sama.gov.sa",
            "u.ae",
            "fcsc.gov.ae",
            "centralbank.ae",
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
        "iitbhu.ac.in",
        "iitindore.ac.in",
        "iitism.ac.in",
        "iitbbs.ac.in",
        "iitp.ac.in",
        "iitgn.ac.in",
        "iitj.ac.in",
        "iitmandi.ac.in",
        "iitrpr.ac.in",
        "iiserpune.ac.in",
        "iisermohali.ac.in",
        "iiserkol.ac.in",
        "iiserbhopal.ac.in",
        "iisertvm.ac.in",
        "nitt.edu",
        "nitk.ac.in",
        "nitrkl.ac.in",
        "tifr.res.in",
        "ncbs.res.in",
        "hri.res.in",
        "iucaa.in",
        "imsc.res.in",
        "rri.res.in",
        "jnu.ac.in",
        "du.ac.in",
        "uohyd.ac.in",
        "bhu.ac.in",
        "jamia.ac.in",
        "amu.ac.in",
        "jadavpuruniversity.in",
        "annauniv.edu",
        "caluniv.ac.in",
        "unipune.ac.in",
        "isical.ac.in",
        "isibang.ac.in",
        "igidr.ac.in",
        "tiss.edu",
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
        "vidhilegalpolicy.in",
        "adrindia.org",
        "takshashila.org.in",
        "gatewayhouse.in",
        "carnegieindia.org",
        # US research labs, national archives, top universities & think tanks
        "nih.gov",
        "ncbi.nlm.nih.gov",
        "pmc.ncbi.nlm.nih.gov",
        "pubmed.ncbi.nlm.nih.gov",
        "nsf.gov",
        "nasa.gov",
        "jpl.nasa.gov",
        "noaa.gov",
        "nist.gov",
        "nationalacademies.org",
        "loc.gov",
        "archives.gov",
        "ornl.gov",
        "llnl.gov",
        "lbl.gov",
        "anl.gov",
        "sandia.gov",
        "bnl.gov",
        "fnal.gov",
        "lanl.gov",
        "pnnl.gov",
        "nrel.gov",
        "whoi.edu",
        "scripps.ucsd.edu",
        "mit.edu",
        "harvard.edu",
        "stanford.edu",
        "slac.stanford.edu",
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
        "pewtrusts.org",
        "cfr.org",
        "carnegieendowment.org",
        "csis.org",
        "piie.com",
        "urban.org",
        "aei.org",
        "cato.org",
        "cbpp.org",
        "epi.org",
        "taxfoundation.org",
        "kff.org",
        "healthdata.org",
        "guttmacher.org",
        "brennancenter.org",
        "eff.org",
        "cdt.org",
        "atlanticcouncil.org",
        "wilsoncenter.org",
        "usip.org",
        "stimson.org",
        "rff.org",
        "c2es.org",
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
        "ecfr.eu",
        # France & continental Europe research institutes, universities & think tanks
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
        "cepr.org",
        "cepii.fr",
        "iddri.org",
        "iris-france.org",
        "ethz.ch",
        "epfl.ch",
        "cern.ch",
        "home.cern",
        "esa.int",
        "mpg.de",
        "helmholtz.de",
        "fraunhofer.de",
        "leibniz-gemeinschaft.de",
        "dfg.de",
        "ki.se",
        "ku.dk",
        "helsinki.fi",
        "tudelft.nl",
        "uu.nl",
        "uva.nl",
        "leidenuniv.nl",
        "kuleuven.be",
        "unibocconi.eu",
        "eui.eu",
        # China, East Asia & Global universities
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
        "u-tokyo.ac.jp",
        "kyoto-u.ac.jp",
        "jaxa.jp",
        "riken.jp",
        "kaist.ac.kr",
        "snu.ac.kr",
        "nus.edu.sg",
        "ntu.edu.sg",
        "isas.nus.edu.sg",
        "a-star.edu.sg",
        "utoronto.ca",
        "mcgill.ca",
        "ubc.ca",
        "anu.edu.au",
        "unimelb.edu.au",
        "sydney.edu.au",
        "unsw.edu.au",
        "uq.edu.au",
        "uct.ac.za",
        "usp.br",
        "unam.mx",
        # Intergovernmental, scientific, human-rights & analytical bodies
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
        "unfccc.int",
        "wmo.int",
        "unep.org",
        "irena.org",
        "bis.org",
        "sipri.org",
        "transparency.org",
        "amnesty.org",
        "hrw.org",
        "freedomhouse.org",
        "v-dem.net",
        "cgdev.org",
        "wri.org",
        "iisd.org",
        "rmi.org",
        "iucn.org",
        "iucnredlist.org",
        "cites.org",
        "gbif.org",
        "climateactiontracker.org",
        "globalcarbonbudget.org",
        "theicct.org",
        "ember-climate.org",
        "ember-energy.org",
        "ourworldindata.org",
        "gapminder.org",
    }
)

PEER_REVIEWED_ACADEMIC_DOMAINS = frozenset(
    {
        "nature.com",
        "science.org",
        "cell.com",
        "thelancet.com",
        "bmj.com",
        "bmjopen.bmj.com",
        "nejm.org",
        "pnas.org",
        "academic.oup.com",
        "cambridge.org",
        "link.springer.com",
        "springer.com",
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
        "journals.plos.org",
        "biomedcentral.com",
        "jamanetwork.com",
        "cochranelibrary.com",
        "annals.org",
        "ahajournals.org",
        "diabetesjournals.org",
        "jci.org",
        "ashpublications.org",
        "aacrjournals.org",
        "ascopubs.org",
        "psychiatryonline.org",
        "psycnet.apa.org",
        "karger.com",
        "annualreviews.org",
        "royalsocietypublishing.org",
        "embopress.org",
        "elifesciences.org",
        "frontiersin.org",
        "ieee.org",
        "ieeexplore.ieee.org",
        "acm.org",
        "dl.acm.org",
        "iopscience.iop.org",
        "pubs.acs.org",
        "pubs.rsc.org",
        "pubs.aip.org",
        "aps.org",
        "journals.aps.org",
        "ams.org",
        "siam.org",
        "degruyter.com",
        "brill.com",
        "muse.jhu.edu",
        "heinonline.org",
        "semanticscholar.org",
        "inspirehep.net",
        "ui.adsabs.harvard.edu",
        "scielo.org",
        "eric.ed.gov",
        "repec.org",
        "ideas.repec.org",
    }
)

PREPRINT_DOMAINS = frozenset(
    {
        "arxiv.org",
        "biorxiv.org",
        "medrxiv.org",
        "ssrn.com",
        "papers.ssrn.com",
        "zenodo.org",
        "osf.io",
        "psyarxiv.com",
        "socarxiv.org",
        "engrxiv.org",
        "eartharxiv.org",
        "chemrxiv.org",
        "techrxiv.org",
        "researchsquare.com",
        "preprints.org",
        "hal.science",
        "philsci-archive.pitt.edu",
        "eprint.iacr.org",
    }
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
        "ansa.it",
        "efe.com",
        "yonhapnews.co.kr",
        # India reputed media, public broadcasters & legal commentary
        "ddnews.gov.in",
        "newsonair.gov.in",
        "thehindu.com",
        "indianexpress.com",
        "hindustantimes.com",
        "deccanherald.com",
        "telegraphindia.com",
        "tribuneindia.com",
        "business-standard.com",
        "livemint.com",
        "economictimes.indiatimes.com",
        "financialexpress.com",
        "scroll.in",
        "thewire.in",
        "indiaspend.com",
        "prsindia.org",
        "scobserver.in",
        "livelaw.in",
        "barandbench.com",
        "scconline.com",
        "indiankanoon.org",
        "altnews.in",
        "boomlive.in",
        "factchecker.in",
        "factly.in",
        "newschecker.in",
        "vishvasnews.com",
        # US / UK / France / Europe / Asia-Pacific quality press & broadcasters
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
        "theatlantic.com",
        "newyorker.com",
        "politico.com",
        "politico.eu",
        "axios.com",
        "csmonitor.com",
        "latimes.com",
        "usatoday.com",
        "lemonde.fr",
        "lefigaro.fr",
        "liberation.fr",
        "france24.com",
        "rfi.fr",
        "dw.com",
        "spiegel.de",
        "zeit.de",
        "faz.net",
        "sueddeutsche.de",
        "elpais.com",
        "corriere.it",
        "nrc.nl",
        "irishtimes.com",
        "rte.ie",
        "swissinfo.ch",
        "scmp.com",
        "xinhuanet.com",
        "news.cn",
        "chinadaily.com.cn",
        "asia.nikkei.com",
        "nikkei.com",
        "japantimes.co.jp",
        "nhk.or.jp",
        "koreaherald.com",
        "koreatimes.co.kr",
        "straitstimes.com",
        "channelnewsasia.com",
        "abc.net.au",
        "smh.com.au",
        "cbc.ca",
        "theglobeandmail.com",
        "aljazeera.com",
        "haaretz.com",
        # Specialist science, tech & medical journalism
        "scientificamerican.com",
        "quantamagazine.org",
        "spectrum.ieee.org",
        "technologyreview.com",
        "arstechnica.com",
        "restofworld.org",
        "wired.com",
        "statnews.com",
        "kffhealthnews.org",
        "medscape.com",
        "mayoclinic.org",
        "clevelandclinic.org",
        "hopkinsmedicine.org",
        "carbonbrief.org",
        "theconversation.com",
        "smithsonianmag.com",
        "nationalgeographic.com",
        # Reference, fact-checking & legal guides
        "britannica.com",
        "encyclopedia.com",
        "plato.stanford.edu",
        "iep.utm.edu",
        "en.wikipedia.org",
        "wikidata.org",
        "scholarpedia.org",
        "mathworld.wolfram.com",
        "merriam-webster.com",
        "oed.com",
        "snopes.com",
        "politifact.com",
        "factcheck.org",
        "fullfact.org",
        "checkyourfact.com",
        "leadstories.com",
        "poynter.org",
        "africacheck.org",
        "chequeado.com",
        "correctiv.org",
        "maldita.es",
        "law.cornell.edu",
        "oyez.org",
        "justia.com",
        "findlaw.com",
        "bailii.org",
        "canlii.org",
        "austlii.edu.au",
        "worldlii.org",
        "commonlii.org",
        "lawfaremedia.org",
        "justsecurity.org",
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

_OFFICIAL_TLD_SUFFIXES = (
    ".gov.in",
    ".nic.in",
    ".gov.jk.in",
    ".jk.gov.in",
    ".gov",
    ".mil",
    ".gov.uk",
    ".gov.scot",
    ".gov.wales",
    ".gov.au",
    ".gc.ca",
    ".gouv.fr",
    ".gouv.qc.ca",
    ".gov.cn",
    ".gov.hk",
    ".europa.eu",
    ".govt.nz",
    ".gv.at",
    ".go.jp",
    ".go.kr",
    ".go.id",
    ".go.th",
    ".go.ke",
    ".go.tz",
    ".gob.es",
    ".gob.mx",
    ".gob.ar",
    ".gob.cl",
    ".gob.pe",
    ".gov.br",
    ".gov.za",
    ".gov.sg",
    ".gov.my",
    ".gov.ph",
    ".gov.ng",
    ".gov.il",
    ".gov.tr",
    ".gov.sa",
    ".gov.ae",
    ".gov.ie",
    ".gov.pl",
    ".gov.it",
    ".gov.pt",
    ".gov.co",
    ".gov.ua",
    ".gov.ru",
    ".gov.bd",
    ".gov.lk",
    ".gov.np",
    ".gov.pk",
    ".gov.eg",
    ".gov.vn",
)

_ACADEMIC_INSTITUTION_SUFFIXES = (
    ".edu",
    ".edu.in",
    ".ac.in",
    ".res.in",
    ".ernet.in",
    ".ac.uk",
    ".edu.cn",
    ".edu.hk",
    ".ac.jp",
    ".ac.kr",
    ".edu.sg",
    ".edu.au",
    ".ac.nz",
    ".ac.za",
    ".ac.il",
    ".ac.at",
    ".ac.be",
    ".ac.th",
    ".ac.id",
    ".ac.ae",
    ".edu.br",
    ".edu.mx",
    ".edu.tr",
    ".edu.pl",
    ".edu.sa",
    ".edu.eg",
    ".edu.pk",
    ".edu.tw",
    ".int",
)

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

GLOBAL_REFERENCE_FALLBACK_DOMAINS: tuple[str, ...] = (
    "reuters.com",
    "apnews.com",
    "bbc.com",
    "britannica.com",
    "ourworldindata.org",
    "en.wikipedia.org",
    "un.org",
    "oecd.org",
    "worldbank.org",
    "nature.com",
    "science.org",
    "theconversation.com",
)

# ---------------------------------------------------------------------------
# Detailed curated source dossiers (frozensets) for every investigation topic
# ---------------------------------------------------------------------------

SCIENCE_HEALTH_SOURCE_DOMAINS = frozenset(
    {
        "who.int",
        "nih.gov",
        "ncbi.nlm.nih.gov",
        "pmc.ncbi.nlm.nih.gov",
        "pubmed.ncbi.nlm.nih.gov",
        "cdc.gov",
        "fda.gov",
        "hhs.gov",
        "cms.gov",
        "ahrq.gov",
        "samhsa.gov",
        "icmr.org.in",
        "mohfw.gov.in",
        "nha.gov.in",
        "nhm.gov.in",
        "abdm.gov.in",
        "fssai.gov.in",
        "cdsco.gov.in",
        "ayush.gov.in",
        "aiims.edu",
        "ukhsa.gov.uk",
        "nice.org.uk",
        "mhra.gov.uk",
        "nhs.uk",
        "england.nhs.uk",
        "ema.europa.eu",
        "efsa.europa.eu",
        "sante.gouv.fr",
        "has-sante.fr",
        "ansm.sante.fr",
        "nhc.gov.cn",
        "inserm.fr",
        "pasteur.fr",
        "cnrs.fr",
        "ki.se",
        "mpg.de",
        "riken.jp",
        "healthdata.org",
        "guttmacher.org",
        "cochranelibrary.com",
        "nature.com",
        "science.org",
        "cell.com",
        "thelancet.com",
        "nejm.org",
        "bmj.com",
        "bmjopen.bmj.com",
        "jamanetwork.com",
        "annals.org",
        "ahajournals.org",
        "diabetesjournals.org",
        "jci.org",
        "ashpublications.org",
        "aacrjournals.org",
        "ascopubs.org",
        "psychiatryonline.org",
        "psycnet.apa.org",
        "pnas.org",
        "plos.org",
        "journals.plos.org",
        "biomedcentral.com",
        "elifesciences.org",
        "embopress.org",
        "frontiersin.org",
        "annualreviews.org",
        "europepmc.org",
        "academic.oup.com",
        "cambridge.org",
        "sciencedirect.com",
        "link.springer.com",
        "springer.com",
        "onlinelibrary.wiley.com",
        "tandfonline.com",
        "karger.com",
        "pubs.acs.org",
        "pubs.rsc.org",
        "royalsociety.org",
        "royalsocietypublishing.org",
        "nationalacademies.org",
        "nsf.gov",
        "nasa.gov",
        "csir.res.in",
        "dbtindia.gov.in",
        "dst.gov.in",
        "tifr.res.in",
        "ncbs.res.in",
        "iisc.ac.in",
        "cern.ch",
        "statnews.com",
        "kff.org",
        "kffhealthnews.org",
        "medscape.com",
        "mayoclinic.org",
        "clevelandclinic.org",
        "hopkinsmedicine.org",
        "scientificamerican.com",
        "quantamagazine.org",
        "medrxiv.org",
        "biorxiv.org",
    }
)

POLITICS_POLICY_SOURCE_DOMAINS = frozenset(
    {
        "india.gov.in",
        "pmindia.gov.in",
        "mha.gov.in",
        "mea.gov.in",
        "lawmin.gov.in",
        "sansad.in",
        "loksabha.nic.in",
        "rajyasabha.nic.in",
        "indiacode.nic.in",
        "legislative.gov.in",
        "egazette.gov.in",
        "lawcommissionofindia.nic.in",
        "sci.gov.in",
        "ecourts.gov.in",
        "judgments.ecourts.gov.in",
        "doj.gov.in",
        "eci.gov.in",
        "jk.gov.in",
        "jkgad.nic.in",
        "ceojk.nic.in",
        "jkhighcourt.nic.in",
        "neva.gov.in",
        "cag.gov.in",
        "cvc.gov.in",
        "lokpal.gov.in",
        "nhrc.nic.in",
        "usa.gov",
        "whitehouse.gov",
        "congress.gov",
        "crsreports.congress.gov",
        "senate.gov",
        "house.gov",
        "supremecourt.gov",
        "uscourts.gov",
        "govinfo.gov",
        "federalregister.gov",
        "justice.gov",
        "state.gov",
        "defense.gov",
        "fec.gov",
        "gov.uk",
        "legislation.gov.uk",
        "parliament.uk",
        "hansard.parliament.uk",
        "supremecourt.uk",
        "judiciary.uk",
        "electoralcommission.org.uk",
        "gouv.fr",
        "legifrance.gouv.fr",
        "assemblee-nationale.fr",
        "senat.fr",
        "conseil-constitutionnel.fr",
        "conseil-etat.fr",
        "courdecassation.fr",
        "gov.cn",
        "npc.gov.cn",
        "court.gov.cn",
        "fmprc.gov.cn",
        "bundesregierung.de",
        "bundestag.de",
        "gesetze-im-internet.de",
        "bundesverfassungsgericht.de",
        "canada.ca",
        "parl.ca",
        "scc-csc.ca",
        "australia.gov.au",
        "aph.gov.au",
        "hcourt.gov.au",
        "eur-lex.europa.eu",
        "ec.europa.eu",
        "europarl.europa.eu",
        "consilium.europa.eu",
        "curia.europa.eu",
        "un.org",
        "docs.un.org",
        "digitallibrary.un.org",
        "treaties.un.org",
        "legal.un.org",
        "icj-cij.org",
        "icc-cpi.int",
        "pca-cpa.org",
        "ohchr.org",
        "unhcr.org",
        "interpol.int",
        "fatf-gafi.org",
        "echr.coe.int",
        "prsindia.org",
        "scobserver.in",
        "livelaw.in",
        "barandbench.com",
        "scconline.com",
        "indiankanoon.org",
        "adrindia.org",
        "vidhilegalpolicy.in",
        "orfonline.org",
        "idsa.in",
        "cprindia.org",
        "brookings.edu",
        "rand.org",
        "pewresearch.org",
        "cfr.org",
        "carnegieendowment.org",
        "csis.org",
        "chathamhouse.org",
        "ecfr.eu",
        "sipri.org",
        "freedomhouse.org",
        "v-dem.net",
        "transparency.org",
        "brennancenter.org",
        "atlanticcouncil.org",
        "sciencespo.fr",
        "law.cornell.edu",
        "oyez.org",
        "justia.com",
        "bailii.org",
        "canlii.org",
        "austlii.edu.au",
        "lawfaremedia.org",
        "justsecurity.org",
        "factcheck.org",
        "politifact.com",
        "fullfact.org",
        "reuters.com",
        "apnews.com",
        "afp.com",
    }
)

ECONOMICS_BUSINESS_SOURCE_DOMAINS = frozenset(
    {
        "rbi.org.in",
        "dbie.rbi.org.in",
        "mospi.gov.in",
        "sebi.gov.in",
        "irdai.gov.in",
        "pfrda.org.in",
        "ibbi.gov.in",
        "npci.org.in",
        "finmin.nic.in",
        "dea.gov.in",
        "indiabudget.gov.in",
        "commerce.gov.in",
        "dpiit.gov.in",
        "dgft.gov.in",
        "mca.gov.in",
        "gstcouncil.gov.in",
        "gst.gov.in",
        "cbic.gov.in",
        "incometax.gov.in",
        "cci.gov.in",
        "niti.gov.in",
        "nabard.org",
        "sidbi.in",
        "federalreserve.gov",
        "fred.stlouisfed.org",
        "newyorkfed.org",
        "chicagofed.org",
        "frbsf.org",
        "atlantafed.org",
        "bls.gov",
        "bea.gov",
        "cbo.gov",
        "gao.gov",
        "sec.gov",
        "cftc.gov",
        "fdic.gov",
        "occ.treas.gov",
        "consumerfinance.gov",
        "treasury.gov",
        "irs.gov",
        "census.gov",
        "commerce.gov",
        "ustr.gov",
        "ftc.gov",
        "sba.gov",
        "ons.gov.uk",
        "bankofengland.co.uk",
        "fca.org.uk",
        "cma.gov.uk",
        "obr.uk",
        "hmrc.gov.uk",
        "companieshouse.gov.uk",
        "insee.fr",
        "banque-france.fr",
        "amf-france.org",
        "economie.gouv.fr",
        "ecb.europa.eu",
        "eurostat.ec.europa.eu",
        "esma.europa.eu",
        "eba.europa.eu",
        "bundesbank.de",
        "destatis.de",
        "boj.or.jp",
        "stat.go.jp",
        "bankofcanada.ca",
        "statcan.gc.ca",
        "rba.gov.au",
        "abs.gov.au",
        "snb.ch",
        "mas.gov.sg",
        "bok.or.kr",
        "stats.gov.cn",
        "pbc.gov.cn",
        "mofcom.gov.cn",
        "hkma.gov.hk",
        "worldbank.org",
        "imf.org",
        "wto.org",
        "oecd.org",
        "bis.org",
        "ilo.org",
        "unctad.org",
        "unido.org",
        "fao.org",
        "nber.org",
        "piie.com",
        "bruegel.org",
        "cepr.org",
        "cgdev.org",
        "taxfoundation.org",
        "cbpp.org",
        "epi.org",
        "repec.org",
        "ideas.repec.org",
        "icrier.org",
        "ncaer.org",
        "nipfp.org.in",
        "igidr.ac.in",
        "ft.com",
        "economist.com",
        "bloomberg.com",
        "wsj.com",
        "business-standard.com",
        "livemint.com",
        "economictimes.indiatimes.com",
        "financialexpress.com",
        "reuters.com",
        "nikkei.com",
        "asia.nikkei.com",
    }
)

TECHNOLOGY_AI_SOURCE_DOMAINS = frozenset(
    {
        "nist.gov",
        "cisa.gov",
        "nsf.gov",
        "ftc.gov",
        "fcc.gov",
        "uspto.gov",
        "copyright.gov",
        "meity.gov.in",
        "trai.gov.in",
        "dot.gov.in",
        "ipindia.gov.in",
        "ukri.org",
        "ofcom.org.uk",
        "ico.org.uk",
        "enisa.europa.eu",
        "cnil.fr",
        "arcom.fr",
        "arcep.fr",
        "inria.fr",
        "cac.gov.cn",
        "miit.gov.cn",
        "most.gov.cn",
        "itu.int",
        "wipo.int",
        "oecd.org",
        "ieee.org",
        "ieeexplore.ieee.org",
        "acm.org",
        "dl.acm.org",
        "mit.edu",
        "stanford.edu",
        "berkeley.edu",
        "cmu.edu",
        "caltech.edu",
        "harvard.edu",
        "princeton.edu",
        "ethz.ch",
        "epfl.ch",
        "tudelft.nl",
        "fraunhofer.de",
        "cern.ch",
        "esa.int",
        "nasa.gov",
        "sandia.gov",
        "ornl.gov",
        "lbl.gov",
        "anl.gov",
        "iisc.ac.in",
        "iitb.ac.in",
        "iitd.ac.in",
        "iitm.ac.in",
        "iitk.ac.in",
        "iitkgp.ac.in",
        "iitr.ac.in",
        "iith.ac.in",
        "isro.gov.in",
        "tsinghua.edu.cn",
        "pku.edu.cn",
        "ustc.edu.cn",
        "ox.ac.uk",
        "cam.ac.uk",
        "imperial.ac.uk",
        "u-tokyo.ac.jp",
        "kaist.ac.kr",
        "nus.edu.sg",
        "ntu.edu.sg",
        "utoronto.ca",
        "nature.com",
        "science.org",
        "pnas.org",
        "sciencedirect.com",
        "link.springer.com",
        "semanticscholar.org",
        "arxiv.org",
        "techrxiv.org",
        "eprint.iacr.org",
        "eff.org",
        "cdt.org",
        "spectrum.ieee.org",
        "technologyreview.com",
        "arstechnica.com",
        "quantamagazine.org",
        "restofworld.org",
        "wired.com",
        "reuters.com",
        "apnews.com",
    }
)

CLIMATE_ENERGY_SOURCE_DOMAINS = frozenset(
    {
        "ipcc.ch",
        "iea.org",
        "unfccc.int",
        "wmo.int",
        "unep.org",
        "irena.org",
        "iaea.org",
        "fao.org",
        "eea.europa.eu",
        "iucn.org",
        "iucnredlist.org",
        "cites.org",
        "gbif.org",
        "noaa.gov",
        "nasa.gov",
        "epa.gov",
        "eia.gov",
        "energy.gov",
        "ferc.gov",
        "nrc.gov",
        "usgs.gov",
        "nrel.gov",
        "lbl.gov",
        "pnnl.gov",
        "whoi.edu",
        "scripps.ucsd.edu",
        "metoffice.gov.uk",
        "ofgem.gov.uk",
        "ademe.fr",
        "meteofrance.fr",
        "ecologie.gouv.fr",
        "moef.gov.in",
        "mnre.gov.in",
        "powermin.gov.in",
        "cea.nic.in",
        "cercind.gov.in",
        "pnrgb.gov.in",
        "coal.gov.in",
        "cpcb.nic.in",
        "imd.gov.in",
        "moes.gov.in",
        "cwc.gov.in",
        "greentribunal.gov.in",
        "mee.gov.cn",
        "nea.gov.cn",
        "cma.gov.cn",
        "ember-climate.org",
        "ember-energy.org",
        "theicct.org",
        "ourworldindata.org",
        "globalcarbonbudget.org",
        "climateactiontracker.org",
        "wri.org",
        "iisd.org",
        "rmi.org",
        "rff.org",
        "c2es.org",
        "iddri.org",
        "carbonbrief.org",
        "eartharxiv.org",
        "nature.com",
        "science.org",
        "pnas.org",
        "sciencedirect.com",
        "link.springer.com",
        "onlinelibrary.wiley.com",
        "pubs.acs.org",
        "iopscience.iop.org",
        "reuters.com",
        "apnews.com",
        "nationalgeographic.com",
    }
)

SOCIETY_CULTURE_SOURCE_DOMAINS = frozenset(
    {
        "census.gov",
        "ed.gov",
        "nces.ed.gov",
        "dol.gov",
        "hud.gov",
        "bjs.ojp.gov",
        "censusindia.gov.in",
        "education.gov.in",
        "labour.gov.in",
        "socialjustice.gov.in",
        "tribal.gov.in",
        "minorityaffairs.gov.in",
        "wcd.nic.in",
        "indiaculture.gov.in",
        "ugc.gov.in",
        "ncw.nic.in",
        "ncpcr.gov.in",
        "nhrc.nic.in",
        "ncrb.gov.in",
        "unesco.org",
        "unicef.org",
        "ilo.org",
        "ohchr.org",
        "unhcr.org",
        "undp.org",
        "unodc.org",
        "loc.gov",
        "archives.gov",
        "nationalarchives.gov.uk",
        "archives-nationales.culture.gouv.fr",
        "ons.gov.uk",
        "insee.fr",
        "statcan.gc.ca",
        "abs.gov.au",
        "destatis.de",
        "pewresearch.org",
        "pewtrusts.org",
        "urban.org",
        "epi.org",
        "cbpp.org",
        "amnesty.org",
        "hrw.org",
        "tiss.edu",
        "ourworldindata.org",
        "gapminder.org",
        "britannica.com",
        "encyclopedia.com",
        "plato.stanford.edu",
        "iep.utm.edu",
        "en.wikipedia.org",
        "wikidata.org",
        "jstor.org",
        "muse.jhu.edu",
        "eric.ed.gov",
        "socarxiv.org",
        "psyarxiv.com",
        "smithsonianmag.com",
        "nationalgeographic.com",
        "theconversation.com",
        "theatlantic.com",
        "newyorker.com",
        "reuters.com",
        "apnews.com",
        "bbc.com",
        "nytimes.com",
        "washingtonpost.com",
        "theguardian.com",
        "npr.org",
        "thehindu.com",
        "indianexpress.com",
        "lemonde.fr",
    }
)

CATEGORY_SOURCE_DOSSIERS: dict[str, frozenset[str]] = {
    "Science & Health": SCIENCE_HEALTH_SOURCE_DOMAINS,
    "Politics & Policy": POLITICS_POLICY_SOURCE_DOMAINS,
    "Economics & Business": ECONOMICS_BUSINESS_SOURCE_DOMAINS,
    "Technology & AI": TECHNOLOGY_AI_SOURCE_DOMAINS,
    "Climate & Energy": CLIMATE_ENERGY_SOURCE_DOMAINS,
    "Society & Culture": SOCIETY_CULTURE_SOURCE_DOMAINS,
    "Other": frozenset(),
}

SUBJECT_BOOST_DOMAINS: dict[str, list[str]] = {
    "Science & Health": [
        "who.int",
        "nih.gov",
        "pubmed.ncbi.nlm.nih.gov",
        "cdc.gov",
        "fda.gov",
        "icmr.org.in",
        "cochranelibrary.com",
        "thelancet.com",
        "nejm.org",
        "bmj.com",
        "nature.com",
        "science.org",
        "jamanetwork.com",
        "pnas.org",
        "cell.com",
        "ema.europa.eu",
        "nice.org.uk",
        "inserm.fr",
        "pasteur.fr",
        "europepmc.org",
        "plos.org",
        "healthdata.org",
        "mayoclinic.org",
        "statnews.com",
    ],
    "Politics & Policy": [
        "gov.in",
        "sansad.in",
        "sci.gov.in",
        "congress.gov",
        "supremecourt.gov",
        "gov.uk",
        "legislation.gov.uk",
        "un.org",
        "eur-lex.europa.eu",
        "brookings.edu",
        "pewresearch.org",
        "reuters.com",
        "indiacode.nic.in",
        "egazette.gov.in",
        "federalregister.gov",
        "govinfo.gov",
        "parliament.uk",
        "legifrance.gouv.fr",
        "icj-cij.org",
        "icc-cpi.int",
        "prsindia.org",
        "chathamhouse.org",
        "orfonline.org",
        "apnews.com",
    ],
    "Economics & Business": [
        "imf.org",
        "worldbank.org",
        "oecd.org",
        "wto.org",
        "federalreserve.gov",
        "bls.gov",
        "bea.gov",
        "rbi.org.in",
        "mospi.gov.in",
        "ecb.europa.eu",
        "ons.gov.uk",
        "nber.org",
        "fred.stlouisfed.org",
        "cbo.gov",
        "sec.gov",
        "bis.org",
        "ilo.org",
        "eurostat.ec.europa.eu",
        "insee.fr",
        "stats.gov.cn",
        "sebi.gov.in",
        "bruegel.org",
        "piie.com",
        "ft.com",
    ],
    "Technology & AI": [
        "nist.gov",
        "cisa.gov",
        "ieee.org",
        "acm.org",
        "oecd.org",
        "meity.gov.in",
        "inria.fr",
        "mit.edu",
        "stanford.edu",
        "nature.com",
        "science.org",
        "arxiv.org",
        "nsf.gov",
        "wipo.int",
        "itu.int",
        "enisa.europa.eu",
        "berkeley.edu",
        "cmu.edu",
        "ethz.ch",
        "iisc.ac.in",
        "ox.ac.uk",
        "dl.acm.org",
        "ieeexplore.ieee.org",
        "spectrum.ieee.org",
    ],
    "Climate & Energy": [
        "ipcc.ch",
        "iea.org",
        "noaa.gov",
        "nasa.gov",
        "epa.gov",
        "eia.gov",
        "energy.gov",
        "ember-energy.org",
        "theicct.org",
        "ourworldindata.org",
        "carbonbrief.org",
        "nature.com",
        "unfccc.int",
        "wmo.int",
        "unep.org",
        "irena.org",
        "iaea.org",
        "usgs.gov",
        "mnre.gov.in",
        "moef.gov.in",
        "wri.org",
        "rmi.org",
        "globalcarbonbudget.org",
        "science.org",
    ],
    "Society & Culture": [
        "unesco.org",
        "unicef.org",
        "ilo.org",
        "ohchr.org",
        "census.gov",
        "censusindia.gov.in",
        "pewresearch.org",
        "ourworldindata.org",
        "loc.gov",
        "archives.gov",
        "britannica.com",
        "reuters.com",
        "nces.ed.gov",
        "education.gov.in",
        "labour.gov.in",
        "nationalarchives.gov.uk",
        "ons.gov.uk",
        "insee.fr",
        "amnesty.org",
        "hrw.org",
        "urban.org",
        "plato.stanford.edu",
        "theconversation.com",
        "bbc.com",
    ],
}

_CATEGORY_ALIASES: dict[str, str] = {
    "science & health": "Science & Health",
    "science and health": "Science & Health",
    "politics & policy": "Politics & Policy",
    "politics and policy": "Politics & Policy",
    "economics & business": "Economics & Business",
    "economics and business": "Economics & Business",
    "technology & ai": "Technology & AI",
    "technology and ai": "Technology & AI",
    "climate & energy": "Climate & Energy",
    "climate and energy": "Climate & Energy",
    "society & culture": "Society & Culture",
    "society and culture": "Society & Culture",
    "other": "Other",
}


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
    matched_categories: tuple[str, ...] = ()
    subject_preferred_domains: tuple[str, ...] = ()
    subject_dossier_domains: frozenset[str] = frozenset()
    subject_fallback_domains: tuple[str, ...] = ()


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

_TECHNOLOGY_AI_PATTERN = re.compile(
    r"\b(?:artificial intelligence|\bai\b|llm|large language model|machine learning|"
    r"deep learning|neural network|generative ai|transformer model|chatbot|openai|"
    r"semiconductor|microchip|gpu|quantum computing|cybersecurity|ransomware|malware|"
    r"encryption|data breach|zero-day|algorithm|software|open source|5g|telecom|"
    r"robotics|autonomous vehicle|self-driving|cloud computing|compute|silicon|chips)\b",
    re.IGNORECASE,
)

_CLIMATE_ENERGY_PATTERN = re.compile(
    r"\b(?:climate change|global warming|greenhouse gas|ghg|emissions|carbon|"
    r"co2|methane|net zero|paris agreement|ipcc|renewable|solar|photovoltaic|"
    r"wind power|wind turbine|hydropower|geothermal|battery|electric vehicle|\bev\b|"
    r"evs|nuclear power|nuclear energy|fossil fuel|coal|oil demand|natural gas|"
    r"power grid|electricity generation|terawatt|megawatt|gigawatt|glacier|"
    r"sea level|deforestation|biodiversity|air pollution|aqi)\b",
    re.IGNORECASE,
)

_SOCIETY_CULTURE_PATTERN = re.compile(
    r"\b(?:education|literacy|school|students|academic performance|remote work|"
    r"employee productivity|workplace|demographics|population|fertility|migration|"
    r"refugee|urbanization|housing|inequality|poverty|gender|minimum wage|unemployment|"
    r"heritage|unesco|monument|language|religion|social media|journalism|human rights|"
    r"civil rights|cultural|museum)\b",
    re.IGNORECASE,
)


def _matches_domain_set(publisher: str, domain_set: frozenset[str]) -> bool:
    return any(publisher == d or publisher.endswith(f".{d}") for d in domain_set)


def _infer_jurisdiction(pub: str) -> str:
    if (
        pub.endswith(".in")
        or _matches_domain_set(pub, PRIMARY_OFFICIAL_INDIA_DOMAINS)
        or pub in {"aiims.edu", "orfonline.org", "idsa.in", "cprindia.org", "icrier.org", "ncaer.org", "prsindia.org", "scobserver.in", "livelaw.in", "barandbench.com", "thehindu.com", "indianexpress.com", "business-standard.com", "livemint.com", "scroll.in", "altnews.in", "boomlive.in", "ptinews.com", "hindustantimes.com", "deccanherald.com", "telegraphindia.com", "tribuneindia.com", "financialexpress.com", "thewire.in", "indiaspend.com", "scconline.com", "indiankanoon.org", "factchecker.in", "factly.in", "newschecker.in", "vishvasnews.com", "adrindia.org", "gatewayhouse.in", "carnegieindia.org", "tiss.edu", "aai.aero", "nabard.org", "icssr.org"}
    ):
        return "india"
    if pub.endswith(".uk") or _matches_domain_set(pub, PRIMARY_OFFICIAL_UK_DOMAINS | {"bbc.com", "ft.com", "theguardian.com", "economist.com", "chathamhouse.org", "rusi.org", "iiss.org", "royalsociety.org", "fullfact.org", "bailii.org"}):
        return "uk"
    if pub.endswith(".fr") or _matches_domain_set(pub, PRIMARY_OFFICIAL_FRANCE_DOMAINS | {"polytechnique.edu", "ens.psl.eu", "psl.eu", "ifri.org", "cepii.fr", "iddri.org", "iris-france.org", "france24.com", "amf-france.org"}):
        return "france"
    if pub.endswith((".cn", ".hk")) or _matches_domain_set(pub, PRIMARY_OFFICIAL_CHINA_DOMAINS | {"xinhuanet.com", "news.cn", "chinadaily.com.cn", "scmp.com"}):
        return "china"
    if (
        pub.endswith((".gov", ".mil", ".edu"))
        or _matches_domain_set(pub, PRIMARY_OFFICIAL_US_DOMAINS)
        or pub in {"oyez.org", "law.cornell.edu", "justia.com", "findlaw.com", "npr.org", "pbs.org", "nytimes.com", "washingtonpost.com", "wsj.com", "brookings.edu", "rand.org", "pewresearch.org", "pewtrusts.org", "cfr.org", "carnegieendowment.org", "csis.org", "piie.com", "urban.org", "aei.org", "cato.org", "cbpp.org", "epi.org", "taxfoundation.org", "nber.org", "propublica.org", "apnews.com", "politico.com", "axios.com", "kff.org", "kffhealthnews.org", "newyorkfed.org", "chicagofed.org", "frbsf.org", "atlantafed.org", "dallasfed.org", "kansascityfed.org", "philadelphiafed.org", "richmondfed.org", "clevelandfed.org", "bostonfed.org", "minneapolisfed.org"}
    ):
        return "us"
    return "international"


def _is_primary_official_domain(pub: str) -> bool:
    return (
        pub.endswith(_OFFICIAL_TLD_SUFFIXES)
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

    if _matches_domain_set(pub, RECOGNISED_INSTITUTION_DOMAINS) or pub.endswith(_ACADEMIC_INSTITUTION_SUFFIXES):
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


def _normalize_category(category: str | None) -> str | None:
    if not category or not isinstance(category, str):
        return None
    cleaned = " ".join(category.strip().split()).lower()
    if not cleaned:
        return None
    return _CATEGORY_ALIASES.get(cleaned)


def detect_research_context(
    claim: str,
    *,
    category: str | None = None,
    jurisdiction_focus: str = "auto",
    source_mode: str = "multi_source",
) -> ResearchContext:
    """Detect jurisdiction priorities and subject-matter retrieval needs for a claim."""
    focus = (jurisdiction_focus or "auto").strip().lower()
    mode = (source_mode or "multi_source").strip().lower()
    explicit_category = _normalize_category(category)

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
    matched_categories: list[str] = []

    def _add_category(label: str) -> None:
        if label != "Other" and label not in matched_categories:
            matched_categories.append(label)

    if explicit_category and explicit_category != "Other":
        _add_category(explicit_category)

    is_biomedical = bool(_BIOMEDICAL_PATTERN.search(claim))
    is_academic = bool(_ACADEMIC_PATTERN.search(claim)) or is_biomedical
    is_legal = bool(_LEGAL_PATTERN.search(claim))
    is_economic = bool(_ECONOMIC_PATTERN.search(claim))
    is_historical = bool(_HISTORICAL_PATTERN.search(claim))
    is_tech_ai = bool(_TECHNOLOGY_AI_PATTERN.search(claim))
    is_climate_energy = bool(_CLIMATE_ENERGY_PATTERN.search(claim))
    is_society_culture = bool(_SOCIETY_CULTURE_PATTERN.search(claim))

    if is_legal:
        subjects.append("legal")
        _add_category("Politics & Policy")
    if is_biomedical:
        subjects.append("medical")
        _add_category("Science & Health")
    if is_academic and "medical" not in subjects:
        subjects.append("academic")
        if not is_climate_energy and not is_tech_ai:
            _add_category("Science & Health")
    if is_economic:
        subjects.append("economic")
        _add_category("Economics & Business")
    if is_tech_ai:
        subjects.append("technology_ai")
        _add_category("Technology & AI")
    if is_climate_energy:
        subjects.append("climate_energy")
        _add_category("Climate & Energy")
    if is_society_culture:
        subjects.append("society_culture")
        _add_category("Society & Culture")
    if is_historical:
        subjects.append("historical")
        if "Politics & Policy" not in matched_categories:
            _add_category("Society & Culture")

    if explicit_category == "Science & Health":
        if "academic" not in subjects and "medical" not in subjects:
            subjects.append("academic")
    elif explicit_category == "Politics & Policy" and "legal" not in subjects:
        subjects.append("politics_policy")
    elif explicit_category == "Economics & Business" and "economic" not in subjects:
        subjects.append("economic")
    elif explicit_category == "Technology & AI" and "technology_ai" not in subjects:
        subjects.append("technology_ai")
    elif explicit_category == "Climate & Energy" and "climate_energy" not in subjects:
        subjects.append("climate_energy")
    elif explicit_category == "Society & Culture" and "society_culture" not in subjects:
        subjects.append("society_culture")

    if not subjects:
        subjects.append("general")

    jurisdiction_domains: list[str] = []
    if "jk" in jurisdictions:
        jurisdiction_domains.extend(JK_BOOST_DOMAINS)
    if "india_states" in jurisdictions:
        jurisdiction_domains.extend(INDIA_STATE_UT_BOOST_DOMAINS)
    if "india" in jurisdictions:
        jurisdiction_domains.extend(INDIA_BOOST_DOMAINS)
    if "us" in jurisdictions:
        jurisdiction_domains.extend(US_BOOST_DOMAINS)
    if "uk" in jurisdictions:
        jurisdiction_domains.extend(UK_BOOST_DOMAINS)
    if "france" in jurisdictions:
        jurisdiction_domains.extend(FRANCE_BOOST_DOMAINS)
    if "china" in jurisdictions:
        jurisdiction_domains.extend(CHINA_BOOST_DOMAINS)
    if focus == "un_intl" or _UN_INTL_PATTERN.search(claim):
        jurisdiction_domains.extend(UN_INTL_BOOST_DOMAINS)
    if mode == "academic_stats":
        jurisdiction_domains.extend(ACADEMIC_STATS_BOOST_DOMAINS)
    elif mode == "primary_only" and not jurisdiction_domains:
        jurisdiction_domains.extend(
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

    subject_wave1_list: list[str] = []
    subject_wave2_list: list[str] = []
    dossier_union: set[str] = set()
    for cat_name in matched_categories:
        boost_list = SUBJECT_BOOST_DOMAINS.get(cat_name, ())
        subject_wave1_list.extend(boost_list[:12])
        subject_wave2_list.extend(boost_list[12:])
        dossier_union.update(CATEGORY_SOURCE_DOSSIERS.get(cat_name, frozenset()))

    deduped_subject_domains = list(dict.fromkeys([*subject_wave1_list, *subject_wave2_list]))

    # Preserve explicit jurisdiction domains first (maintaining country authority priority),
    # and populate/supplement with matched subject-matter trusted domains.
    combined_preferred = list(dict.fromkeys([*jurisdiction_domains, *deduped_subject_domains]))
    wave1_head = set(combined_preferred[:12]) | set(deduped_subject_domains[:12])
    fallback_domains = tuple(
        dict.fromkeys(
            [
                *[d for d in subject_wave2_list if d not in wave1_head],
                *[d for d in GLOBAL_REFERENCE_FALLBACK_DOMAINS if d not in wave1_head],
            ]
        )
    )

    use_academic = (
        (mode == "academic_stats")
        or is_academic
        or "economic" in subjects
        or "climate_energy" in subjects
        or "technology_ai" in subjects
        or explicit_category in {"Science & Health", "Economics & Business", "Technology & AI", "Climate & Energy"}
    )

    return ResearchContext(
        jurisdictions=tuple(jurisdictions),
        subjects=tuple(subjects),
        preferred_domains=combined_preferred,
        use_academic_apis=use_academic,
        use_biomedical_api=is_biomedical or explicit_category == "Science & Health",
        matched_categories=tuple(matched_categories),
        subject_preferred_domains=tuple(deduped_subject_domains),
        subject_dossier_domains=frozenset(dossier_union),
        subject_fallback_domains=fallback_domains,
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

    if context.subject_dossier_domains and classification.tier_rank >= 2 and _matches_domain_set(
        pub, context.subject_dossier_domains
    ):
        score += 5

    if "legal" in context.subjects and classification.document_type == "official_record_or_data":
        score += 5
    if ("academic" in context.subjects or "medical" in context.subjects) and classification.tier_rank in {3, 4}:
        score += 4
    if classification.document_type == "official_announcement" and "legal" in context.subjects:
        score -= 2
    return score
