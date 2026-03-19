"""
Email Validator - Flask API Server
Port: 8089
Validates email addresses with comprehensive checks and stores results with SCD Type 2 history.
"""

import re
import json
import hashlib
import smtplib
import socket
import uuid
import csv
import io
import os
import threading
from datetime import datetime
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
import psycopg2
import psycopg2.extras
import dns.resolver

app = Flask(__name__, static_folder='.')
CORS(app)

# ─── Database ────────────────────────────────────────────────────────────────

DB_CONFIG = {
    'dbname': 'email_validator',
    'user': 'postgres',
    'password': 'postgres',
    'host': 'localhost',
    'port': 5432
}

def get_db():
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = False
    return conn

def query_db(sql, params=None, fetchone=False, fetchall=False, commit=False):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql, params)
        result = None
        if fetchone:
            result = cur.fetchone()
        elif fetchall:
            result = cur.fetchall()
        if commit:
            conn.commit()
        return result
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

# ─── Disposable domains list ─────────────────────────────────────────────────

DISPOSABLE_DOMAINS = {
    "mailinator.com", "guerrillamail.com", "tempmail.com", "throwaway.email",
    "yopmail.com", "sharklasers.com", "guerrillamailblock.com", "grr.la",
    "dispostable.com", "mailnesia.com", "maildrop.cc", "discard.email",
    "mailcatch.com", "trashmail.com", "trashmail.net", "trashmail.org",
    "trashmail.me", "trashmail.at", "trash-mail.com", "10minutemail.com",
    "10minutemail.net", "tempail.com", "tempr.email", "temp-mail.org",
    "temp-mail.io", "fakeinbox.com", "emailondeck.com", "getnada.com",
    "mohmal.com", "burnermail.io", "inboxbear.com", "spamgourmet.com",
    "mytemp.email", "mailsac.com", "tempinbox.com", "harakirimail.com",
    "mailnull.com", "jetable.org", "trashymail.com", "incognitomail.com",
    "mailexpire.com", "tempmailo.com", "tempmailaddress.com", "emailfake.com",
    "crazymailing.com", "armyspy.com", "dayrep.com", "einrot.com",
    "fleckens.hu", "gustr.com", "jourrapide.com", "rhyta.com",
    "superrito.com", "teleworm.us", "mailforspam.com", "spam4.me",
    "binkmail.com", "bobmail.info", "chammy.info", "devnullmail.com",
    "dingbone.com", "fudgerub.com", "lookugly.com", "mailinater.com",
    "mailismagic.com", "mailmetrash.com", "mailquack.com", "mezimages.net",
    "mintemail.com", "mt2015.com", "nobulk.com", "nowmymail.com",
    "spamfree24.org", "spamhereplease.com", "tempomail.fr", "thankyou2010.com",
    "trashinbox.com", "trbvm.com", "trashymail.net", "wegwerfmail.de",
    "wegwerfmail.net", "wegwerfmail.org", "wh4f.org", "yolanda.com",
    "zoemail.org", "mailzilla.com", "guerrillamail.info", "guerrillamail.net",
    "guerrillamail.org", "guerrillamail.de", "guerrillamailblock.com",
    "spam.la", "emkei.cz", "0-mail.com", "027168.com", "0815.ru",
    "0clickemail.com", "10minut.com.pl", "10minutemail.co.za", "1pad.de",
    "20minutemail.com", "2prong.com", "30minutemail.com", "3d-painting.com",
    "4warding.com", "4warding.net", "4warding.org", "5ymail.com",
    "6paq.com", "7tags.com", "9ox.net", "a-bc.net",
    "agedmail.com", "amilegit.com", "anonbox.net", "anonymbox.com",
    "antichef.com", "antichef.net", "antispam.de", "baxomale.ht.cx",
    "beefmilk.com", "bigstring.com", "binkmail.com", "bio-muesli.net",
    "bobmail.info", "bodhi.lawlita.com", "bofthew.com", "bootybay.de",
    "brefmail.com", "brennendesreich.de", "broadbandninja.com", "bsnow.net",
    "bugmenot.com", "bumpymail.com", "casualdx.com", "centermail.com",
    "centermail.net", "chogmail.com", "choicemail1.com", "cool.fr.nf",
    "correo.blogos.net", "cosmorph.com", "courriel.fr.nf", "courrieltemporaire.com",
    "cubiclink.com", "curryworld.de", "cust.in", "dacoolest.com",
    "dandikmail.com", "dayrep.com", "deadaddress.com", "deadspam.com",
    "despam.it", "despammed.com", "devnullmail.com", "dfgh.net",
    "digitalsanctuary.com", "discardmail.com", "discardmail.de",
    "disposableaddress.com", "disposableemailaddresses.emailmiser.com",
    "disposableinbox.com", "dispose.it", "dm.w3internet.co.uk",
    "dodgeit.com", "dodgit.com", "dodgit.org", "dontreg.com",
    "dontsendmespam.de", "drdrb.com", "dump-email.info", "dumpandjunk.com",
    "dumpyemail.com", "e4ward.com", "easytrashmail.com", "einrot.com",
    "email60.com", "emailgo.de", "emailias.com", "emailigo.de",
    "emailinfive.com", "emaillime.com", "emailmiser.com", "emailproxsy.com",
    "emails.ga", "emailsensei.com", "emailtemporario.com.br", "emailto.de",
    "emailwarden.com", "emailx.at.hm", "emailxfer.com", "emz.net",
    "enterto.com", "ephemail.net", "etranquil.com", "etranquil.net",
    "etranquil.org", "evopo.com", "explodemail.com", "express.net.ua",
    "eyepaste.com", "fakeinbox.com", "fastacura.com", "fastchevy.com",
    "fastchrysler.com", "fastkawasaki.com", "fastmazda.com", "fastmitsubishi.com",
    "fastnissan.com", "fastsubaru.com", "fastsuzuki.com", "fasttoyota.com",
    "fastyamaha.com", "filzmail.com", "fixmail.tk", "fizmail.com",
    "fr33mail.info", "frapmail.com", "front14.org", "fux0ringduh.com",
    "garliclife.com", "get1mail.com", "get2mail.fr", "getairmail.com",
    "getmails.eu", "getonemail.com", "getonemail.net", "ghosttexter.de",
    "girlsundertheinfluence.com", "gishpuppy.com", "goemailgo.com",
    "gotmail.com", "gotmail.net", "gotmail.org", "gotti.otherinbox.com",
    "great-host.in", "greensloth.com", "gsrv.co.uk", "guerrillamail.biz",
    "h.mintemail.com", "haltospam.com", "hatespam.org", "herp.in",
    "hidemail.de", "hidzz.com", "hotpop.com", "hulapla.de",
    "ieatspam.eu", "ieatspam.info", "imails.info", "inbax.tk",
    "inbox.si", "inboxalias.com", "inboxclean.com", "inboxclean.org",
    "incognitomail.com", "incognitomail.net", "incognitomail.org",
    "insorg-mail.info", "ipoo.org", "irish2me.com", "iwi.net",
    "jetable.com", "jetable.fr.nf", "jetable.net", "jetable.org",
    "jnxjn.com", "jourrapide.com", "jsrsolutions.com", "kasmail.com",
    "kaspop.com", "keepmymail.com", "killmail.com", "killmail.net",
    "kir.ch.tc", "klassmaster.com", "klassmaster.net", "klzlk.com",
    "koszmail.pl", "kurzepost.de", "lawlita.com", "letthemeatspam.com",
    "lhsdv.com", "lifebyfood.com", "link2mail.net", "litedrop.com",
    "lol.ovpn.to", "lolfreak.net", "lookugly.com", "lopl.co.cc",
    "lortemail.dk", "lr78.com", "maboard.com", "mail-hierarchie.de",
    "mail.by", "mail.mezimages.net", "mail.zp.ua", "mail2rss.org",
    "mail333.com", "mailbidon.com", "mailblocks.com", "mailbucket.org",
    "mailcat.biz", "mailcatch.com", "mailde.de", "mailde.info",
    "maildrop.cc", "maildrop.cf", "maildrop.ga", "maildrop.gq",
    "maildrop.ml", "mailexpire.com", "mailfa.tk", "mailfreeonline.com",
    "mailguard.me", "mailhazard.com", "mailhazard.us", "mailhz.me",
    "mailimate.com", "mailin8r.com", "mailinater.com", "mailinator.com",
    "mailinator.net", "mailinator.org", "mailinator2.com", "mailincubator.com",
    "mailismagic.com", "mailme.ir", "mailme.lv", "mailmetrash.com",
    "mailmoat.com", "mailnator.com", "mailnesia.com", "mailnull.com",
    "mailorg.org", "mailpick.biz", "mailquack.com", "mailscrap.com",
    "mailshell.com", "mailsiphon.com", "mailslite.com", "mailtemp.info",
    "mailtothis.com", "mailtrash.net", "mailzilla.com", "mailzilla.org",
    "makemetheking.com", "manifestgenerator.com", "mbx.cc", "mega.zik.dj",
    "meinspamschutz.de", "meltmail.com", "messagebeamer.de", "mezimages.net",
    "mfsa.ru", "mierdamail.com", "ministry-of-silly-walks.de", "mintemail.com",
    "misterpinball.de", "mmmmail.com", "moakt.com", "mobi.web.id",
    "mobileninja.co.uk", "mohmal.com", "moncourrier.fr.nf", "monemail.fr.nf",
    "monmail.fr.nf", "monumentmail.com", "ms9.mailslite.com", "msa.minsmail.com",
    "mt2009.com", "mt2014.com", "mx0.wwwnew.eu", "my10minutemail.com",
    "mycard.net.ua", "mycleaninbox.net", "myemailboxy.com", "mymail-in.net",
    "mypacks.net", "mypartyclip.de", "myphantom.com", "myspaceinc.com",
    "myspaceinc.net", "myspaceinc.org", "myspacepimpedup.com", "mytemp.email",
    "mytempemail.com", "mytempmail.com", "mytrashmail.com", "neomailbox.com",
    "nepwk.com", "nervmich.net", "nervtansen.de", "netmails.com",
    "netmails.net", "neverbox.com", "no-spam.ws", "nobulk.com",
    "noclickemail.com", "nogmailspam.info", "nomail.xl.cx", "nomail2me.com",
    "nomorespamemails.com", "nospam.ze.tc", "nospam4.us", "nospamfor.us",
    "nospammail.net", "nothingtoseehere.ca", "nowmymail.com", "nurfuerspam.de",
    "nus.edu.sg", "nwldx.com", "objectmail.com", "obobbo.com",
    "onewaymail.com", "oopi.org", "ordinaryamerican.net", "otherinbox.com",
    "ourklips.com", "outlawspam.com", "ovpn.to", "owlpic.com",
    "pancakemail.com", "pimpedupmyspace.com", "pjjkp.com", "plexolan.de",
    "pookmail.com", "privacy.net", "privatdemail.net", "proxymail.eu",
    "prtnx.com", "putthisinyouremail.com", "qq.com", "quickinbox.com",
    "rcpt.at", "reallymymail.com", "recode.me", "recursor.net",
    "regbypass.com", "regbypass.comsafe-mail.net", "rejectmail.com",
    "reliable-mail.com", "rhyta.com", "rklips.com", "rmqkr.net",
    "royal.net", "rppkn.com", "rtrtr.com", "s0ny.net",
    "safe-mail.net", "safersignup.de", "safetymail.info", "safetypost.de",
    "sandelf.de", "saynotospams.com", "scatmail.com", "schafmail.de",
    "selfdestructingmail.com", "sendspamhere.com", "sharklasers.com",
    "shieldedmail.com", "shiftmail.com", "shitmail.me", "shortmail.net",
    "sibmail.com", "sinnlos-mail.de", "skeefmail.com", "slaskpost.se",
    "slipry.net", "slopsbox.com", "slowslow.de", "smashmail.de",
    "smellfear.com", "snakemail.com", "sneakemail.com", "sneakymail.de",
    "snkmail.com", "sofimail.com", "sofort-mail.de", "softpls.asia",
    "sogetthis.com", "soodonims.com", "spam.la", "spam.su",
    "spam4.me", "spamavert.com", "spambob.com", "spambob.net",
    "spambob.org", "spambog.com", "spambog.de", "spambog.ru",
    "spambox.info", "spambox.irishspringrealty.com", "spambox.us",
    "spamcannon.com", "spamcannon.net", "spamcero.com", "spamcon.org",
    "spamcorptastic.com", "spamcowboy.com", "spamcowboy.net",
    "spamcowboy.org", "spamday.com", "spamex.com", "spamfighter.cf",
    "spamfighter.ga", "spamfighter.gq", "spamfighter.ml", "spamfighter.tk",
    "spamfree24.com", "spamfree24.de", "spamfree24.eu", "spamfree24.info",
    "spamfree24.net", "spamfree24.org", "spamgoes.in", "spamherelots.com",
    "spamhereplease.com", "spamhole.com", "spamify.com", "spaminator.de",
    "spamkill.info", "spaml.com", "spaml.de", "spammotel.com",
    "spamobox.com", "spamoff.de", "spamslicer.com", "spamspot.com",
    "spamstack.net", "spamthis.co.uk", "spamthisplease.com", "spamtrail.com",
    "spamtrap.ro", "speed.1s.fr", "spoofmail.de", "stuffmail.de",
    "supergreatmail.com", "supermailer.jp", "superrito.com", "superstachel.de",
    "suremail.info", "svk.jp", "sweetxxx.de", "tafmail.com",
    "tagyoureit.com", "talkinator.com", "tapchicuoihoi.com", "teleworm.us",
    "temp.emeraldcraft.com", "temp.headstrong.de", "tempalias.com",
    "tempe4mail.com", "tempemail.biz", "tempemail.co.za", "tempemail.com",
    "tempemail.net", "tempinbox.co.uk", "tempinbox.com", "tempmail.eu",
    "tempmail.it", "tempmail2.com", "tempmaildemo.com", "tempmailer.com",
    "tempmailer.de", "tempomail.fr", "temporarily.de", "temporarioemail.com.br",
    "temporaryemail.net", "temporaryemail.us", "temporaryforwarding.com",
    "temporaryinbox.com", "temporarymailaddress.com", "tempthe.net",
    "thankyou2010.com", "thc.st", "thecriminals.com", "thisisnotmyrealemail.com",
    "thismail.net", "throwawayemailaddress.com", "tilien.com", "tittbit.in",
    "tizi.com", "tmailinator.com", "toiea.com", "toomail.biz",
    "topranklist.de", "tradermail.info", "trash-amil.com", "trash-mail.at",
    "trash-mail.com", "trash-mail.de", "trash2009.com", "trash2010.com",
    "trash2011.com", "trashdevil.com", "trashdevil.de", "trashmail.at",
    "trashmail.com", "trashmail.de", "trashmail.me", "trashmail.net",
    "trashmail.org", "trashmail.ws", "trashmailer.com", "trashymail.com",
    "trashymail.net", "trbvm.com", "trbvn.com", "trialmail.de",
    "turual.com", "twinmail.de", "tyldd.com", "uggsrock.com",
    "umail.net", "upliftnow.com", "uplipht.com", "venompen.com",
    "veryreallvemail.com", "viditag.com", "viewcastmedia.com",
    "viewcastmedia.net", "viewcastmedia.org", "vomoto.com", "vpn.st",
    "vsimcard.com", "vubby.com", "wasteland.rfc822.org", "webemail.me",
    "weg-werf-email.de", "wegwerfadresse.de", "wegwerfemail.com",
    "wegwerfemail.de", "wegwerfmail.de", "wegwerfmail.info", "wegwerfmail.net",
    "wegwerfmail.org", "wh4f.org", "whatiaas.com", "whatpaas.com",
    "whyspam.me", "wikidocuslice.com", "willhackforfood.biz",
    "willselfdestruct.com", "winemaven.info", "wronghead.com",
    "wuzup.net", "wuzupmail.net", "wwwnew.eu", "x.ip6.li",
    "xagloo.com", "xemaps.com", "xents.com", "xjoi.com",
    "xmaily.com", "xoxy.net", "yep.it", "yogamaven.com",
    "yolanda.com", "yopmail.com", "yopmail.fr", "yopmail.net",
    "yourdomain.com", "ypmail.webarnak.fr.eu.org", "yuurok.com",
    "z1p.biz", "za.com", "zehnminutenmail.de", "zetmail.com",
    "zippymail.info", "zoaxe.com", "zoemail.org",
}

FREE_PROVIDERS = {
    # Google
    'gmail.com', 'googlemail.com',
    # Microsoft (Outlook/Hotmail/Live/MSN)
    'outlook.com', 'hotmail.com', 'live.com', 'msn.com',
    'hotmail.nl', 'hotmail.co.uk', 'hotmail.fr', 'hotmail.de', 'hotmail.it', 'hotmail.es', 'hotmail.be',
    'outlook.nl', 'outlook.fr', 'outlook.de', 'outlook.it', 'outlook.es', 'outlook.be', 'outlook.co.uk',
    'live.nl', 'live.co.uk', 'live.fr', 'live.de', 'live.it', 'live.be', 'live.se', 'live.no', 'live.dk',
    'msn.nl', 'msn.com',
    # Yahoo
    'yahoo.com', 'yahoo.nl', 'yahoo.co.uk', 'yahoo.fr', 'yahoo.de', 'yahoo.co.jp', 'yahoo.it', 'yahoo.es',
    'ymail.com', 'rocketmail.com',
    # Apple
    'icloud.com', 'me.com', 'mac.com',
    # AOL
    'aol.com', 'aol.nl', 'aol.co.uk',
    # ProtonMail
    'protonmail.com', 'proton.me', 'pm.me',
    # Duits
    'gmx.com', 'gmx.de', 'gmx.net', 'gmx.at', 'gmx.ch', 'gmx.nl',
    'web.de', 't-online.de', 'freenet.de', 'arcor.de',
    # Nederlands
    'kpnmail.nl', 'ziggo.nl', 'xs4all.nl', 'hetnet.nl', 'home.nl', 'planet.nl', 'casema.nl', 'chello.nl',
    'upcmail.nl', 'telfort.nl', 'tele2.nl', 'quicknet.nl', 'versatel.nl',
    # Overig
    'mail.com', 'email.com', 'zoho.com', 'yandex.com', 'yandex.ru',
    'mail.ru', 'inbox.com', 'fastmail.com', 'tutanota.com', 'tuta.com',
    'hey.com', 'disroot.org',
}

ROLE_BASED_LOCAL_PARTS = {
    'info', 'admin', 'support', 'noreply', 'no-reply', 'postmaster',
    'webmaster', 'sales', 'contact', 'help', 'abuse', 'security',
    'billing', 'office', 'hr', 'marketing', 'press', 'legal', 'compliance',
    'hostmaster', 'mailer-daemon', 'root', 'www', 'ftp', 'usenet',
    'news', 'uucp', 'spam',
}

PROVIDER_NAMES = {
    'gmail.com': 'Google Gmail', 'yahoo.com': 'Yahoo Mail',
    'hotmail.com': 'Microsoft Hotmail', 'outlook.com': 'Microsoft Outlook',
    'aol.com': 'AOL Mail', 'icloud.com': 'Apple iCloud',
    'mail.com': 'Mail.com', 'protonmail.com': 'ProtonMail',
    'proton.me': 'ProtonMail', 'pm.me': 'ProtonMail',
    'zoho.com': 'Zoho Mail', 'yandex.com': 'Yandex Mail',
    'gmx.com': 'GMX Mail', 'gmx.de': 'GMX Mail', 'gmx.net': 'GMX Mail',
    'live.com': 'Microsoft Live', 'msn.com': 'MSN',
    'tutanota.com': 'Tutanota', 'fastmail.com': 'Fastmail',
    'mail.ru': 'Mail.ru', 'web.de': 'WEB.DE',
}

TYPO_MAP = {
    'gmial.com': 'gmail.com', 'gmai.com': 'gmail.com', 'gamil.com': 'gmail.com',
    'gmal.com': 'gmail.com', 'gmali.com': 'gmail.com', 'gmail.co': 'gmail.com',
    'gmail.cm': 'gmail.com', 'gmail.om': 'gmail.com', 'gmaill.com': 'gmail.com',
    'gmil.com': 'gmail.com', 'gnail.com': 'gmail.com', 'gmail.con': 'gmail.com',
    'gmail.cmo': 'gmail.com', 'gmail.comm': 'gmail.com',
    'hotmial.com': 'hotmail.com', 'hotmal.com': 'hotmail.com',
    'hotmai.com': 'hotmail.com', 'hotamil.com': 'hotmail.com',
    'hotmail.co': 'hotmail.com', 'hotmail.cm': 'hotmail.com',
    'hotmaill.com': 'hotmail.com', 'hotmail.con': 'hotmail.com',
    'yahooo.com': 'yahoo.com', 'yaho.com': 'yahoo.com',
    'yhoo.com': 'yahoo.com', 'yahoo.co': 'yahoo.com',
    'yahoo.cm': 'yahoo.com', 'yahoo.con': 'yahoo.com',
    'yhaoo.com': 'yahoo.com', 'yaoo.com': 'yahoo.com',
    'outlok.com': 'outlook.com', 'outloo.com': 'outlook.com',
    'outlool.com': 'outlook.com', 'outllook.com': 'outlook.com',
    'outlook.co': 'outlook.com', 'outlook.cm': 'outlook.com',
    'outlook.con': 'outlook.com', 'outlouk.com': 'outlook.com',
    'protonmal.com': 'protonmail.com', 'protonmial.com': 'protonmail.com',
    'protonmail.co': 'protonmail.com',
    'iclod.com': 'icloud.com', 'icloud.co': 'icloud.com',
    'icoud.com': 'icloud.com', 'icluod.com': 'icloud.com',
}

# ─── Email Validation Logic ──────────────────────────────────────────────────

EMAIL_REGEX = re.compile(
    r'^[a-zA-Z0-9.!#$%&\'*+/=?^_`{|}~-]+@'
    r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?'
    r'(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
)

def check_syntax(email):
    """Check email syntax per RFC 5321."""
    if not email or not isinstance(email, str):
        return False, "E-mailadres is leeg"
    email = email.strip().lower()
    if len(email) > 320:
        return False, "E-mailadres is te lang (max 320 tekens)"
    if '@' not in email:
        return False, "Geen @ teken gevonden"
    local, domain = email.rsplit('@', 1)
    if len(local) > 64:
        return False, "Lokaal deel te lang (max 64 tekens)"
    if len(domain) > 255:
        return False, "Domein te lang (max 255 tekens)"
    if not local:
        return False, "Lokaal deel is leeg"
    if not domain:
        return False, "Domein is leeg"
    if '..' in email:
        return False, "Dubbele punt gevonden"
    if not EMAIL_REGEX.match(email):
        return False, "Ongeldig formaat"
    if '.' not in domain:
        return False, "Domein mist een punt"
    return True, None

def check_domain(domain):
    """Check if domain exists via DNS A record. Returns (exists, list_of_ips)."""
    ips = []
    try:
        answers = dns.resolver.resolve(domain, 'A')
        ips.extend([str(r) for r in answers])
    except Exception:
        pass
    try:
        answers = dns.resolver.resolve(domain, 'AAAA')
        ips.extend([str(r) for r in answers])
    except Exception:
        pass
    return len(ips) > 0, ips

def check_mx(domain):
    """Get MX records for domain with IP resolution."""
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        records = []
        for rdata in answers:
            host = str(rdata.exchange).rstrip('.')
            # Resolve MX host IP
            mx_ip = None
            try:
                mx_answers = dns.resolver.resolve(host, 'A')
                mx_ip = str(mx_answers[0])
            except Exception:
                pass
            records.append({
                'priority': rdata.preference,
                'host': host,
                'ip': mx_ip
            })
        records.sort(key=lambda x: x['priority'])
        return True, records
    except Exception:
        return False, []

def check_smtp(email, mx_host):
    """Verify email via SMTP RCPT TO."""
    try:
        with smtplib.SMTP(timeout=10) as smtp:
            smtp.connect(mx_host, 25)
            smtp.ehlo('validator.local')
            smtp.mail('check@validator.local')
            code, msg = smtp.rcpt(email)
            response = f"{code} {msg.decode('utf-8', errors='replace')}"
            return code == 250, response
    except smtplib.SMTPServerDisconnected:
        return None, "Server verbroken"
    except smtplib.SMTPConnectError:
        return None, "Kan niet verbinden"
    except socket.timeout:
        return None, "Timeout"
    except Exception as e:
        return None, str(e)[:200]

def check_catch_all(domain, mx_host):
    """Check if domain is catch-all by testing a random address."""
    random_local = f"nonexistent-test-{uuid.uuid4().hex[:8]}"
    try:
        with smtplib.SMTP(timeout=10) as smtp:
            smtp.connect(mx_host, 25)
            smtp.ehlo('validator.local')
            smtp.mail('check@validator.local')
            code, _ = smtp.rcpt(f"{random_local}@{domain}")
            return code == 250
    except Exception:
        return None

def check_spf(domain):
    """Check for SPF record."""
    try:
        answers = dns.resolver.resolve(domain, 'TXT')
        for rdata in answers:
            txt = str(rdata).strip('"')
            if txt.startswith('v=spf1'):
                return True, txt
        return False, None
    except Exception:
        return False, None

def check_dmarc(domain):
    """Check for DMARC record."""
    try:
        answers = dns.resolver.resolve(f'_dmarc.{domain}', 'TXT')
        for rdata in answers:
            txt = str(rdata).strip('"')
            if 'v=DMARC1' in txt.upper():
                return True, txt
        return False, None
    except Exception:
        return False, None

def check_gravatar(email):
    """Check if email has a Gravatar."""
    import urllib.request
    email_hash = hashlib.md5(email.strip().lower().encode()).hexdigest()
    url = f"https://gravatar.com/avatar/{email_hash}?d=404"
    try:
        req = urllib.request.Request(url, method='HEAD')
        resp = urllib.request.urlopen(req, timeout=5)
        return resp.status == 200, email_hash
    except Exception:
        return False, email_hash

def check_typo(domain):
    """Check for common domain typos."""
    return TYPO_MAP.get(domain)

def calculate_score(result):
    """Calculate overall email score 0-100 with breakdown."""
    breakdown = []

    if result.get('syntax_valid'):
        breakdown.append({'check': 'Syntax geldig', 'points': 15, 'max': 15})
    else:
        breakdown.append({'check': 'Syntax ongeldig', 'points': 0, 'max': 15})

    if result.get('domain_exists'):
        breakdown.append({'check': 'Domein bestaat', 'points': 15, 'max': 15})
    else:
        breakdown.append({'check': 'Domein niet gevonden', 'points': 0, 'max': 15})

    if result.get('mx_valid'):
        breakdown.append({'check': 'MX Records gevonden', 'points': 20, 'max': 20})
    else:
        breakdown.append({'check': 'Geen MX Records', 'points': 0, 'max': 20})

    if result.get('smtp_valid') is True:
        breakdown.append({'check': 'SMTP geverifieerd', 'points': 25, 'max': 25})
    elif result.get('smtp_valid') is None:
        breakdown.append({'check': 'SMTP niet geverifieerd (server blokkeerde)', 'points': 0, 'max': 25})
    else:
        breakdown.append({'check': 'SMTP verificatie mislukt', 'points': 0, 'max': 25})

    if result.get('is_disposable') == False:
        breakdown.append({'check': 'Geen wegwerp-adres', 'points': 10, 'max': 10})
    else:
        breakdown.append({'check': 'Wegwerp-adres (-10)', 'points': 0, 'max': 10})

    if result.get('has_spf'):
        breakdown.append({'check': 'SPF Record aanwezig', 'points': 5, 'max': 5})
    else:
        breakdown.append({'check': 'Geen SPF Record', 'points': 0, 'max': 5})

    if result.get('has_dmarc'):
        breakdown.append({'check': 'DMARC Record aanwezig', 'points': 5, 'max': 5})
    else:
        breakdown.append({'check': 'Geen DMARC Record', 'points': 0, 'max': 5})

    if result.get('has_gravatar'):
        breakdown.append({'check': 'Gravatar gevonden', 'points': 5, 'max': 5})
    else:
        breakdown.append({'check': 'Geen Gravatar', 'points': 0, 'max': 5})

    score = sum(b['points'] for b in breakdown)
    return score, breakdown

def validate_email(email, check_source='web', batch_id=None):
    """Run all validation checks on an email address."""
    email = email.strip().lower()
    result = {'email': email, 'check_source': check_source, 'batch_id': batch_id}

    # 1. Syntax
    syntax_ok, syntax_err = check_syntax(email)
    result['syntax_valid'] = syntax_ok
    result['syntax_error'] = syntax_err

    if not syntax_ok:
        result['is_valid'] = False
        score, breakdown = calculate_score(result)
        result['score'] = score
        result['score_breakdown'] = breakdown
        return result

    local, domain = email.rsplit('@', 1)
    result['domain'] = domain

    # 2. Typo suggestion
    typo = check_typo(domain)
    result['typo_suggestion'] = f"{local}@{typo}" if typo else None

    # 3. Disposable
    result['is_disposable'] = domain in DISPOSABLE_DOMAINS

    # 4. Role-based
    result['is_role_based'] = local in ROLE_BASED_LOCAL_PARTS

    # 5. Free provider
    result['is_free_provider'] = domain in FREE_PROVIDERS
    # Provider detectie: eerst statisch, dan via MX records
    result['provider_name'] = PROVIDER_NAMES.get(domain)
    if not result['provider_name'] and result.get('mx_records'):
        # Detecteer provider via MX server hostname
        mx_hosts = ' '.join([mx.get('host','') for mx in result['mx_records']]).lower()
        MX_PROVIDER_MAP = {
            'google': 'Google (Gmail/Workspace)',
            'outlook.com': 'Microsoft (Outlook/365)',
            'protection.outlook': 'Microsoft (Outlook/365)',
            'yahoodns': 'Yahoo Mail',
            'yahoo.com': 'Yahoo Mail',
            'icloud.com': 'Apple iCloud',
            'apple.com': 'Apple',
            'protonmail': 'ProtonMail',
            'zoho': 'Zoho Mail',
            'yandex': 'Yandex Mail',
            'gmx.net': 'GMX Mail',
            'mail.ru': 'Mail.ru',
            'ovh.net': 'OVH',
            'transip.nl': 'TransIP',
            'mimecast': 'Mimecast (zakelijk)',
            'barracuda': 'Barracuda (zakelijk)',
            'pphosted': 'Proofpoint (zakelijk)',
            'messagelabs': 'Broadcom/Symantec (zakelijk)',
            'sophos': 'Sophos (zakelijk)',
            'securemx': 'Zakelijke mail gateway',
        }
        for pattern, name in MX_PROVIDER_MAP.items():
            if pattern in mx_hosts:
                result['provider_name'] = name
                # Als MX naar bekende gratis provider wijst, markeer als free
                if pattern in ('google', 'outlook.com', 'protection.outlook', 'yahoodns', 'yahoo.com', 'icloud.com'):
                    result['is_free_provider'] = True
                break

    # 6. Domain DNS
    domain_exists, domain_ips = check_domain(domain)
    result['domain_exists'] = domain_exists
    result['domain_ips'] = domain_ips

    # 7. MX Records
    mx_valid, mx_records = check_mx(domain)
    result['mx_valid'] = mx_valid
    result['mx_records'] = mx_records
    result['mx_records_detail'] = mx_records  # includes ip field

    # 8. SPF
    has_spf, spf_record = check_spf(domain)
    result['has_spf'] = has_spf
    result['spf_record'] = spf_record

    # 9. DMARC
    has_dmarc, dmarc_record = check_dmarc(domain)
    result['has_dmarc'] = has_dmarc
    result['dmarc_record'] = dmarc_record

    # 10. DKIM (can't check without sending, set to None)
    result['has_dkim'] = None

    # 11. SMTP verification
    if mx_valid and mx_records:
        mx_host = mx_records[0]['host']
        result['smtp_server'] = mx_host
        smtp_valid, smtp_response = check_smtp(email, mx_host)
        result['smtp_valid'] = smtp_valid
        result['smtp_response'] = smtp_response
        if smtp_valid is not True and smtp_valid is not None:
            result['smtp_error'] = smtp_response
        elif smtp_valid is None:
            result['smtp_error'] = smtp_response
        else:
            result['smtp_error'] = None

        # 12. Catch-all
        result['is_catch_all'] = check_catch_all(domain, mx_host)
    else:
        result['smtp_valid'] = None
        result['smtp_response'] = "Geen MX records gevonden"
        result['smtp_server'] = None
        result['smtp_error'] = "Geen MX records gevonden"
        result['is_catch_all'] = None

    # 13. Gravatar
    has_gravatar, _ = check_gravatar(email)
    result['has_gravatar'] = has_gravatar

    # Calculate score and validity
    score, breakdown = calculate_score(result)
    result['score'] = score
    result['score_breakdown'] = breakdown
    result['is_valid'] = result['score'] >= 40

    return result

# ─── Database Operations ─────────────────────────────────────────────────────

def save_result(result):
    """Save validation result with SCD Type 2 logic."""
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Close existing active record
        cur.execute("""
            UPDATE email_checks
            SET geldig_tot = CURRENT_TIMESTAMP, is_actueel = FALSE
            WHERE email = %s AND is_actueel = TRUE
        """, (result['email'],))

        # Insert new record
        cur.execute("""
            INSERT INTO email_checks (
                email, is_valid, score,
                syntax_valid, syntax_error, domain_exists, domain,
                mx_records, mx_valid, smtp_valid, smtp_response,
                is_disposable, is_role_based, is_free_provider, provider_name,
                is_catch_all, has_spf, has_dkim, has_dmarc,
                spf_record, dmarc_record, has_gravatar, typo_suggestion,
                check_source, batch_id,
                smtp_server, smtp_error, domain_ips,
                geldig_van, is_actueel
            ) VALUES (
                %(email)s, %(is_valid)s, %(score)s,
                %(syntax_valid)s, %(syntax_error)s, %(domain_exists)s, %(domain)s,
                %(mx_records)s, %(mx_valid)s, %(smtp_valid)s, %(smtp_response)s,
                %(is_disposable)s, %(is_role_based)s, %(is_free_provider)s, %(provider_name)s,
                %(is_catch_all)s, %(has_spf)s, %(has_dkim)s, %(has_dmarc)s,
                %(spf_record)s, %(dmarc_record)s, %(has_gravatar)s, %(typo_suggestion)s,
                %(check_source)s, %(batch_id)s,
                %(smtp_server)s, %(smtp_error)s, %(domain_ips)s,
                CURRENT_TIMESTAMP, TRUE
            )
            RETURNING id, geldig_van, created_at
        """, {
            'email': result.get('email'),
            'is_valid': result.get('is_valid'),
            'score': result.get('score'),
            'syntax_valid': result.get('syntax_valid'),
            'syntax_error': result.get('syntax_error'),
            'domain_exists': result.get('domain_exists'),
            'domain': result.get('domain'),
            'mx_records': json.dumps(result.get('mx_records')) if result.get('mx_records') else None,
            'mx_valid': result.get('mx_valid'),
            'smtp_valid': result.get('smtp_valid'),
            'smtp_response': result.get('smtp_response'),
            'is_disposable': result.get('is_disposable'),
            'is_role_based': result.get('is_role_based'),
            'is_free_provider': result.get('is_free_provider'),
            'provider_name': result.get('provider_name'),
            'is_catch_all': result.get('is_catch_all'),
            'has_spf': result.get('has_spf'),
            'has_dkim': result.get('has_dkim'),
            'has_dmarc': result.get('has_dmarc'),
            'spf_record': result.get('spf_record'),
            'dmarc_record': result.get('dmarc_record'),
            'has_gravatar': result.get('has_gravatar'),
            'typo_suggestion': result.get('typo_suggestion'),
            'check_source': result.get('check_source', 'web'),
            'batch_id': result.get('batch_id'),
            'smtp_server': result.get('smtp_server'),
            'smtp_error': result.get('smtp_error'),
            'domain_ips': result.get('domain_ips'),
        })
        row = cur.fetchone()
        conn.commit()
        result['id'] = row['id']
        result['geldig_van'] = row['geldig_van'].isoformat() if row['geldig_van'] else None
        result['created_at'] = row['created_at'].isoformat() if row['created_at'] else None
        return result
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory('.', filename)

@app.route('/api/validate', methods=['POST'])
def api_validate():
    data = request.get_json()
    if not data or 'email' not in data:
        return jsonify({'error': 'E-mailadres is vereist'}), 400
    email = data['email'].strip()
    if not email:
        return jsonify({'error': 'E-mailadres is leeg'}), 400
    try:
        result = validate_email(email, check_source='web')
        saved = save_result(result)
        return jsonify(saved)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/validate/bulk', methods=['POST'])
def api_validate_bulk():
    emails = []
    filename = 'paste'

    if 'file' in request.files:
        f = request.files['file']
        filename = f.filename or 'upload'
        if filename.endswith('.csv'):
            content = f.read().decode('utf-8', errors='replace')
            reader = csv.reader(io.StringIO(content))
            for row in reader:
                for cell in row:
                    cell = cell.strip()
                    if '@' in cell:
                        emails.append(cell)
        elif filename.endswith(('.xlsx', '.xls')):
            import openpyxl
            wb = openpyxl.load_workbook(f, read_only=True)
            for ws in wb.worksheets:
                for row in ws.iter_rows(values_only=True):
                    for cell in row:
                        if cell and isinstance(cell, str) and '@' in cell:
                            emails.append(cell.strip())
            wb.close()
        else:
            return jsonify({'error': 'Ongeldig bestandstype. Gebruik CSV of Excel.'}), 400
    elif request.is_json:
        data = request.get_json()
        emails = data.get('emails', [])
    else:
        return jsonify({'error': 'Geen bestand of e-mailadressen opgegeven'}), 400

    if not emails:
        return jsonify({'error': 'Geen e-mailadressen gevonden'}), 400

    # Deduplicate
    emails = list(dict.fromkeys(emails))

    # Create bulk upload record
    batch_id = str(uuid.uuid4())
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO bulk_uploads (id, filename, total_count, status)
            VALUES (%s, %s, %s, 'processing')
        """, (batch_id, filename, len(emails)))
        conn.commit()
    finally:
        conn.close()

    # Process in background thread
    def process_bulk(batch_id, emails):
        valid_count = 0
        invalid_count = 0
        for i, email in enumerate(emails):
            try:
                result = validate_email(email, check_source='bulk', batch_id=batch_id)
                save_result(result)
                if result.get('is_valid'):
                    valid_count += 1
                else:
                    invalid_count += 1
            except Exception:
                invalid_count += 1

            conn = get_db()
            try:
                cur = conn.cursor()
                cur.execute("""
                    UPDATE bulk_uploads
                    SET processed_count = %s, valid_count = %s, invalid_count = %s
                    WHERE id = %s
                """, (i + 1, valid_count, invalid_count, batch_id))
                conn.commit()
            finally:
                conn.close()

        conn = get_db()
        try:
            cur = conn.cursor()
            cur.execute("""
                UPDATE bulk_uploads
                SET status = 'completed', completed_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (batch_id,))
            conn.commit()
        finally:
            conn.close()

    thread = threading.Thread(target=process_bulk, args=(batch_id, emails))
    thread.daemon = True
    thread.start()

    return jsonify({
        'batch_id': batch_id,
        'total_count': len(emails),
        'status': 'processing'
    })

@app.route('/api/batch/<batch_id>')
def api_batch(batch_id):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM bulk_uploads WHERE id = %s", (batch_id,))
        batch = cur.fetchone()
        if not batch:
            return jsonify({'error': 'Batch niet gevonden'}), 404

        cur.execute("""
            SELECT email, is_valid, score, domain, is_disposable, is_role_based,
                   is_free_provider, provider_name, mx_valid, smtp_valid,
                   has_spf, has_dmarc, has_gravatar, typo_suggestion, syntax_error,
                   created_at
            FROM email_checks
            WHERE batch_id = %s AND is_actueel = TRUE
            ORDER BY created_at
        """, (batch_id,))
        results = cur.fetchall()

        return jsonify({
            'batch': {k: (v.isoformat() if isinstance(v, datetime) else str(v) if isinstance(v, uuid.UUID) else v) for k, v in batch.items()},
            'results': [{k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in r.items()} for r in results]
        })
    finally:
        conn.close()

@app.route('/api/history/<email>')
def api_history(email):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT * FROM email_checks
            WHERE email = %s
            ORDER BY geldig_van DESC
        """, (email.lower().strip(),))
        rows = cur.fetchall()
        results = []
        for r in rows:
            item = {}
            for k, v in r.items():
                if isinstance(v, datetime):
                    item[k] = v.isoformat()
                elif isinstance(v, uuid.UUID):
                    item[k] = str(v)
                else:
                    item[k] = v
            results.append(item)
        return jsonify(results)
    finally:
        conn.close()

@app.route('/api/stats')
def api_stats():
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Total checked
        cur.execute("SELECT COUNT(*) as total FROM email_checks WHERE is_actueel = TRUE")
        total = cur.fetchone()['total']

        # Valid count
        cur.execute("SELECT COUNT(*) as valid FROM email_checks WHERE is_actueel = TRUE AND is_valid = TRUE")
        valid = cur.fetchone()['valid']

        # Invalid count
        invalid = total - valid

        # Average score
        cur.execute("SELECT COALESCE(AVG(score), 0) as avg_score FROM email_checks WHERE is_actueel = TRUE")
        avg_score = round(cur.fetchone()['avg_score'], 1)

        # Top domains
        cur.execute("""
            SELECT domain, COUNT(*) as count
            FROM email_checks
            WHERE is_actueel = TRUE AND domain IS NOT NULL
            GROUP BY domain
            ORDER BY count DESC
            LIMIT 10
        """)
        top_domains = cur.fetchall()

        # Disposable count
        cur.execute("SELECT COUNT(*) as count FROM email_checks WHERE is_actueel = TRUE AND is_disposable = TRUE")
        disposable_count = cur.fetchone()['count']

        # Checks per day (last 30 days)
        cur.execute("""
            SELECT DATE(created_at) as dag, COUNT(*) as count
            FROM email_checks
            WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'
            GROUP BY DATE(created_at)
            ORDER BY dag
        """)
        per_day = [{'dag': r['dag'].isoformat(), 'count': r['count']} for r in cur.fetchall()]

        return jsonify({
            'total': total,
            'valid': valid,
            'invalid': invalid,
            'avg_score': avg_score,
            'top_domains': [dict(r) for r in top_domains],
            'disposable_count': disposable_count,
            'per_day': per_day
        })
    finally:
        conn.close()

@app.route('/api/recent')
def api_recent():
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT email, is_valid, score, domain, is_disposable, provider_name,
                   created_at, check_source
            FROM email_checks
            WHERE is_actueel = TRUE
            ORDER BY created_at DESC
            LIMIT 50
        """)
        rows = cur.fetchall()
        results = []
        for r in rows:
            item = {}
            for k, v in r.items():
                if isinstance(v, datetime):
                    item[k] = v.isoformat()
                else:
                    item[k] = v
            results.append(item)
        return jsonify(results)
    finally:
        conn.close()

@app.route('/api/export/<batch_id>')
def api_export(batch_id):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT email, is_valid, score, domain, syntax_valid, domain_exists,
                   mx_valid, smtp_valid, is_disposable, is_role_based,
                   is_free_provider, provider_name, is_catch_all,
                   has_spf, has_dmarc, has_gravatar, typo_suggestion, smtp_response,
                   created_at
            FROM email_checks
            WHERE batch_id = %s AND is_actueel = TRUE
            ORDER BY email
        """, (batch_id,))
        rows = cur.fetchall()

        if not rows:
            return jsonify({'error': 'Geen resultaten gevonden'}), 404

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            clean = {}
            for k, v in row.items():
                if isinstance(v, datetime):
                    clean[k] = v.isoformat()
                elif isinstance(v, bool):
                    clean[k] = 'Ja' if v else 'Nee'
                elif v is None:
                    clean[k] = ''
                else:
                    clean[k] = v
            writer.writerow(clean)

        response = Response(output.getvalue(), mimetype='text/csv')
        response.headers['Content-Disposition'] = f'attachment; filename=email_validatie_{batch_id}.csv'
        return response
    finally:
        conn.close()

# ─── Bounce Test ──────────────────────────────────────────────────────────────

SMTP_BOUNCE_CODES = {
    550: 'Mailbox niet gevonden',
    551: 'Gebruiker niet lokaal',
    552: 'Mailbox vol',
    553: 'Mailbox naam niet toegestaan',
    554: 'Transactie mislukt',
}

@app.route('/api/verify-send', methods=['POST'])
def api_verify_send():
    data = request.get_json()
    if not data or 'email' not in data:
        return jsonify({'error': 'E-mailadres is vereist'}), 400

    email = data['email'].strip().lower()
    syntax_ok, _ = check_syntax(email)
    if not syntax_ok:
        return jsonify({'error': 'Ongeldig e-mailadres'}), 400

    _, domain = email.rsplit('@', 1)
    mx_valid, mx_records = check_mx(domain)
    if not mx_valid or not mx_records:
        return jsonify({
            'success': False,
            'error': 'Geen MX records gevonden voor dit domein',
            'error_code': None
        })

    mx_host = mx_records[0]['host']
    result = {
        'email': email,
        'smtp_server': mx_host,
        'success': False,
        'error': None,
        'error_code': None,
        'response': None,
    }

    try:
        with smtplib.SMTP(timeout=15) as smtp:
            smtp.connect(mx_host, 25)
            smtp.ehlo('validator.local')
            smtp.mail('verify@validator.local')
            code, msg = smtp.rcpt(email)
            response_str = f"{code} {msg.decode('utf-8', errors='replace')}"

            if code == 250:
                # Try sending the actual test email
                try:
                    smtp.data(
                        b"Subject: Email Verificatie Test - Data Consultants\r\n"
                        b"From: verify@validator.local\r\n"
                        b"To: " + email.encode() + b"\r\n"
                        b"Content-Type: text/plain; charset=utf-8\r\n"
                        b"\r\n"
                        b"Dit is een automatische test om te controleren of dit emailadres bereikbaar is.\r\n"
                        b"U hoeft niet te reageren.\r\n"
                    )
                    result['success'] = True
                    result['response'] = 'Verzonden'
                except smtplib.SMTPDataError as e:
                    result['error_code'] = e.smtp_code
                    result['error'] = SMTP_BOUNCE_CODES.get(e.smtp_code, str(e.smtp_error))
                    result['response'] = f"{e.smtp_code} {e.smtp_error}"
            else:
                result['error_code'] = code
                result['error'] = SMTP_BOUNCE_CODES.get(code, response_str)
                result['response'] = response_str

    except smtplib.SMTPConnectError:
        result['error'] = 'Kan niet verbinden met mailserver'
    except socket.timeout:
        result['error'] = 'Timeout bij verbinden met mailserver'
    except Exception as e:
        result['error'] = str(e)[:300]

    # Store bounce test result in database
    try:
        bounce_result_str = result['response'] or result['error'] or 'Onbekend'
        if result['success']:
            bounce_result_str = 'Verzonden'
        query_db("""
            UPDATE email_checks
            SET bounce_test_sent = TRUE,
                bounce_test_result = %s,
                bounce_test_at = CURRENT_TIMESTAMP
            WHERE email = %s AND is_actueel = TRUE
        """, (bounce_result_str, email), commit=True)
    except Exception:
        pass

    return jsonify(result)

# ─── Main ────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 60)
    print("  Email Validator Server")
    print("  http://localhost:8089")
    print("=" * 60)
    app.run(host='0.0.0.0', port=8089, debug=True)
