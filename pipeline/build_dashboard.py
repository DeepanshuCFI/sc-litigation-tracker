#!/usr/bin/env python3
"""Generate docs/index.html from data/cases.json.

Layout follows the Crashfree India design system (CFI_Skill v2.2) to the letter:
section wrapper (max-w-7xl, px-6/10, py-24/32), background rotation
(background -> brand-lite -> brand), section anatomy (eyebrow -> two-line H2 ->
lead -> grid), Montserrat + Geist only, semantic color tokens only (all tints
via color-mix from :root tokens — never hardcode a color below :root).
The docket is split into three Supreme Court sections: PIL & Writs / Suo Motu /
Appeals & References — cases self-sort by case_type. A case whose `court` is
not the Supreme Court goes to a fourth section, High Courts, with its own
directions listed on the case; those stay out of the Supreme Court ledger and
out of every headline count.

Settled design decision (Deepanshu, 7 Jul 2026): card radius is 16px — the
real rendering of the spec's `rounded-2xl` class on the Tailwind stack that
crashfreeindia.org uses; the spec prose's "(12px)" is a transcription slip.
Featured panels (brand-section cards) are 24px (`rounded-3xl`).
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "data" / "cases.json").read_text())

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (GTM-WFTKTVLQ, sends to Google Analytics) -->
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-WFTKTVLQ"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Court Watch: Road Safety in the Supreme Court and High Courts — Crashfree India</title>
<meta name="description" content="Every systemic road-safety case before the Supreme Court of India, tracked order by order, with a live ledger of the deadlines the court set and what came of them. Plus selected suo motu matters in the High Courts.">
<link rel="canonical" href="https://courtwatch.crashfreeindia.org/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Crashfree India">
<meta property="og:title" content="Court Watch — road safety in the Supreme Court and High Courts">
<meta property="og:description" content="Every systemic road-safety case before the Supreme Court, tracked order by order, with a live ledger of the deadlines the court set. Plus selected suo motu matters in the High Courts.">
<meta property="og:url" content="https://courtwatch.crashfreeindia.org/">
<meta property="og:image" content="https://courtwatch.crashfreeindia.org/og-card.png?v=2">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#4736FE">
<link rel="icon" type="image/png" sizes="32x32" href="data:image/png;base64,__FAV32__">
<link rel="icon" type="image/png" sizes="16x16" href="data:image/png;base64,__FAV16__">
<style>
@font-face{font-family:'Montserrat';font-style:normal;font-weight:100 900;font-display:swap;src:url(data:font/woff2;base64,__MONT__) format('woff2')}
@font-face{font-family:'Geist';font-style:normal;font-weight:100 900;font-display:swap;src:url(data:font/woff2;base64,__GEIST__) format('woff2')}
:root{
  --brand:#4736FE; --brand-lite:#F8F7FF; --lavender:#F3F1FF; --lav-text:#C8C0FF;
  --danger:#F10015; --warning:#F57C00; --success:#00AA44;
  --dark:#1a1c1c; --muted:#727084; --border:#EDEEF2; --white:#FFFFFF;
}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:Geist,-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;color:var(--dark);background:var(--white);line-height:1.6;font-size:16px}
h1,h2,h3,h4{font-family:Montserrat,-apple-system,sans-serif}
a{color:var(--brand);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1280px;margin:0 auto;padding:0 24px}
@media(min-width:768px){.wrap{padding:0 40px}}
section{border-top:1px solid var(--border);scroll-margin-top:76px}

/* sticky section nav */
.jumpnav{display:none}
@media(max-width:1023px){
.jumpnav{display:block;position:relative;position:sticky;top:0;z-index:50;background:var(--white);border-bottom:1px solid var(--border)}
.jumpnav .wrap{display:flex;gap:2px;flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;padding:6px 16px;scrollbar-width:none}
.jumpnav .wrap::-webkit-scrollbar{display:none}
.jumpnav::after{content:"";position:absolute;top:0;right:0;bottom:0;width:44px;background:linear-gradient(to left,#fff 20%,rgba(255,255,255,0));pointer-events:none;opacity:1;transition:opacity .15s}
.jumpnav.pn-end::after{opacity:0}
}
.jumpnav .wrap{display:flex;gap:4px;overflow-x:auto;padding-top:8px;padding-bottom:8px;align-items:center;scrollbar-width:none}
@media(min-width:768px){.jumpnav .wrap{padding-left:28px;padding-right:28px}}
.jumpnav .wrap::-webkit-scrollbar{display:none}
.jn{font-family:Montserrat;font-size:13px;font-weight:600;color:var(--muted);padding:8px 12px;border-radius:9999px;white-space:nowrap;display:inline-flex;align-items:center;gap:6px;text-decoration:none;transition:color .12s,background .12s}
.jn:hover{color:var(--brand);text-decoration:none}
.jn:hover{color:var(--brand);background:var(--brand-lite);text-decoration:none}
.jn .n{font-size:11px;color:var(--brand);font-weight:700}
.sect{padding:64px 0}
@media(min-width:1024px){.sect{padding:88px 0}}
@media(max-width:520px){.sect{padding:56px 0}}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-family:Montserrat;font-size:11px;font-weight:500;letter-spacing:.25em;color:var(--brand);text-transform:uppercase}
.h2{margin-top:24px;max-width:896px;font-size:clamp(32px,4.2vw,48px);font-weight:700;line-height:1.05;letter-spacing:-.01em}
.h2 .accent{color:var(--brand)}
.lead{margin-top:24px;max-width:768px;font-size:16px;color:var(--muted)}
@media(min-width:640px){.lead{font-size:18px}}

/* hero */
.hero{position:relative;border-top:none;padding:64px 0 56px;overflow:hidden}
@media(min-width:1024px){.hero{padding:72px 0 56px}}
.hero .glow{position:absolute;inset:0;z-index:-1;background:radial-gradient(circle at 18% 18%,color-mix(in srgb,var(--brand) 22%,transparent),transparent 60%)}
.hero h1{margin-top:24px;max-width:920px;font-size:clamp(40px,6vw,64px);font-weight:700;line-height:1.02;letter-spacing:-.01em}
.hero h1 .accent{color:var(--brand)}
/* three lines on a phone: "Road safety in the" must fit one line, so the size follows the width */
@media(max-width:520px){.hero h1{font-size:min(40px,9vw)}}
.hero .meta{margin-top:16px;font-size:14px;color:var(--muted)}
.cta-row{margin-top:32px;display:flex;flex-wrap:wrap;gap:12px}
.btn{display:inline-flex;align-items:center;gap:8px;height:48px;padding:0 28px;border-radius:9999px;font-family:Geist;font-size:16px;cursor:pointer;transition:.15s;text-decoration:none}
.btn:hover{text-decoration:none}
.btn-primary{background:var(--brand);color:var(--white);border:none;box-shadow:0 10px 24px color-mix(in srgb,var(--brand) 30%,transparent)}
.btn-primary:hover{background:color-mix(in srgb,var(--brand) 90%,transparent)}
.btn-secondary{background:var(--white);color:var(--dark);border:1px solid var(--border)}
.btn-secondary:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent)}
.btn svg{flex:0 0 auto}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px;margin-top:36px}
.stat{border:1px solid var(--border);border-radius:16px;background:var(--white);padding:24px;transition:.15s}
.stat:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent);box-shadow:0 8px 24px color-mix(in srgb,var(--brand) 5%,transparent)}
.ic{width:36px;height:36px;border-radius:12px;display:grid;place-items:center;margin-bottom:14px}
.ic svg{width:18px;height:18px}
.ic-blue{background:var(--lavender);color:var(--brand)}
.ic-orange{background:#FFF1E2;color:var(--warning)}
.ic-red{background:#FFE8EA;color:var(--danger)}
.ic-green{background:#E4F7EC;color:var(--success)}
.stat .num{font-family:Montserrat;font-size:36px;font-weight:700;color:var(--brand);line-height:1}
.stat .num.watch{color:var(--warning)}
.stat .num.red{color:var(--danger)}
.stat .num.green{color:var(--success)}
a.stat{display:block;text-decoration:none;color:inherit}
a.stat:hover{text-decoration:none}
.stat .lbl{margin-top:8px;font-size:14px;color:var(--muted)}

/* filters */
.filters{margin-top:36px;display:flex;flex-wrap:wrap;gap:12px;align-items:center}
.fbtn{font-family:Montserrat;font-size:12px;font-weight:600;letter-spacing:.05em;min-height:44px;padding:0 20px;border:1px solid var(--border);background:var(--white);color:var(--muted);border-radius:9999px;cursor:pointer;transition:.15s}
.fbtn:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent);color:var(--brand)}
.fbtn.active{background:var(--brand);border-color:var(--brand);color:var(--white)}
.search{flex:1;min-width:240px;max-width:380px;min-height:44px;border:1px solid var(--border);border-radius:9999px;padding:0 20px;font-size:16px;font-family:inherit;color:var(--dark);outline:none;background:var(--white)}
.search:focus{border-color:color-mix(in srgb,var(--brand) 50%,transparent)}
.tchips{margin-top:16px;display:flex;flex-wrap:wrap;gap:8px}
.tchip{display:inline-flex;align-items:center;font-size:12px;min-height:44px;border:1px solid var(--border);background:var(--white);color:var(--muted);border-radius:9999px;padding:0 16px;cursor:pointer;transition:.15s}
.tchip:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent)}
.tchip.active{background:color-mix(in srgb,var(--brand) 10%,transparent);border-color:color-mix(in srgb,var(--brand) 25%,transparent);color:var(--brand);font-weight:500}
.fnote{margin-top:16px;font-size:13px;color:var(--muted)}

/* docket group sections */
.group-top{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;flex-wrap:wrap}
.gcount{text-align:right}
.gcount .num{font-family:Montserrat;font-size:clamp(60px,7vw,96px);font-weight:700;color:var(--brand);line-height:.9}
.gcount .lbl{font-size:14px;color:var(--muted);margin-top:4px}
.case-list{margin-top:36px}
.case{border:1px solid var(--border);border-radius:16px;background:var(--white);padding:24px;margin-bottom:20px;transition:.15s}
.case:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent);box-shadow:0 8px 24px color-mix(in srgb,var(--brand) 5%,transparent)}
.case-head{display:flex;flex-wrap:wrap;gap:12px;align-items:center}
.case h3{font-size:20px;font-weight:600;line-height:1.4;flex:1 1 340px}
.chip-type{font-family:Montserrat;font-size:10.5px;font-weight:700;letter-spacing:.2em;text-transform:uppercase;border-radius:9999px;padding:6px 14px;background:color-mix(in srgb,var(--brand) 10%,transparent);border:1px solid color-mix(in srgb,var(--brand) 25%,transparent);color:var(--brand);white-space:nowrap}
.badge{font-family:Montserrat;font-size:10.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;border-radius:9999px;padding:6px 14px;white-space:nowrap}
.badge.pending{background:color-mix(in srgb,var(--brand) 10%,transparent);color:var(--brand);border:1px solid color-mix(in srgb,var(--brand) 25%,transparent)}
.badge.monitoring{background:color-mix(in srgb,var(--warning) 10%,transparent);color:var(--warning);border:1px solid color-mix(in srgb,var(--warning) 30%,transparent)}
.badge.disposed{background:var(--brand-lite);color:var(--muted);border:1px solid var(--border)}
.badge.new{background:color-mix(in srgb,var(--success) 10%,transparent);color:var(--success);border:1px solid color-mix(in srgb,var(--success) 30%,transparent)}
.case .meta{width:100%;margin-top:4px;font-size:14px;color:var(--muted)}
.case .meta b{color:var(--dark);font-weight:500}
.case .why{margin-top:16px;font-size:15px;color:var(--muted);max-width:900px}
.case .latest{margin-top:16px;border-left:3px solid var(--brand);background:var(--brand-lite);border-radius:0 12px 12px 0;padding:12px 16px;font-size:14px}
.case .latest b{font-family:Montserrat;font-size:11px;font-weight:700;letter-spacing:.15em;color:var(--brand);display:block;margin-bottom:4px}
.chip-court{font-family:Montserrat;font-size:10.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;border-radius:9999px;padding:6px 14px;background:var(--white);border:1px solid var(--border);color:var(--dark);max-width:100%}
.hcdirs{margin-top:16px;border:1px solid var(--border);border-radius:12px;padding:16px 18px 4px;background:var(--white)}
.hcdirs h4{font-family:Montserrat;font-size:11px;font-weight:700;letter-spacing:.15em;text-transform:uppercase;color:var(--brand)}
.hcdir{padding:14px 0;border-top:1px solid var(--border)}
.hcdirs h4 + .hcdir{border-top:0}
.hcdir .dcard-head{align-items:flex-start}
.hcdir .dmeta{margin-top:10px}
.osrc{color:var(--muted);font-size:12.5px}
.themes{margin-top:16px;display:flex;flex-wrap:wrap;gap:8px}
.theme{font-size:12px;border:1px solid var(--border);background:var(--white);color:var(--muted);border-radius:9999px;padding:4px 12px}
.toggle{margin-top:16px;font-family:Montserrat;font-size:12px;font-weight:600;letter-spacing:.08em;color:var(--brand);background:none;border:none;cursor:pointer;padding:8px 0;min-height:44px}
.timeline{display:none;margin-top:16px;border-top:1px solid var(--border);padding-top:16px}
.timeline.open{display:block}
.trow{display:flex;gap:16px;padding:8px 0;font-size:14px}
.trow .dot{flex:0 0 8px;height:8px;border-radius:50%;background:var(--border);margin-top:8px}
.trow.major .dot{background:var(--brand)}
.trow .tdate{flex:0 0 96px;color:var(--muted);font-variant-numeric:tabular-nums}
.trow.major .tdate{color:var(--dark);font-weight:500}
.trow .tbody{flex:1;min-width:0;overflow-wrap:break-word}
.trow .tbody .gist{color:var(--dark)}
.trow .tbody a{font-size:13px;white-space:nowrap}
.tmore{font-size:13px;color:var(--muted);padding:8px 0 0 120px;font-style:italic}
.gempty{margin-top:36px;padding:32px 0;color:var(--muted);font-size:15px}
.bg-lite{background:var(--brand-lite)}
.bg-lite .case,.bg-lite .stat{background:var(--white)}

/* coming up strip */
.upcoming{padding:48px 0}
.upcoming .uhead{display:flex;align-items:baseline;gap:16px;flex-wrap:wrap}
.upcoming .usub{font-size:14px;color:var(--muted)}
.utrack{margin-top:24px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:16px;align-items:start}
.ucard{max-width:600px;border:1px solid var(--border);border-radius:16px;background:var(--white);padding:20px 22px;transition:.15s;color:inherit}
.ucard .ukinds{display:flex;gap:8px;flex-wrap:wrap}
.ucard .ucase{display:block;margin-top:12px;font-family:Montserrat;font-size:15px;font-weight:600;color:var(--dark);line-height:1.35}
.ucard .ucase:hover{color:var(--brand)}
.ucard .udue{margin-top:14px;padding-top:12px;border-top:1px solid var(--border);list-style:none}
.ucard .udue li{font-size:13.5px;line-height:1.45;margin-top:8px}
.ucard .udue li:first-child{margin-top:0}
.ucard .udue a{color:var(--dark);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.ucard .udue a:hover{color:var(--brand)}
.ucard .udue .uauth{color:var(--muted);font-weight:500}
.ucard .umore{display:inline-flex;align-items:center;min-height:32px;margin-top:10px;font-size:13px;font-weight:500}
.umore-dates{margin-top:16px;font-size:13px;color:var(--muted)}
.ucard:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent);text-decoration:none}
.ucard .udate{font-family:Montserrat;font-size:13px;font-weight:700;letter-spacing:.06em;color:var(--brand)}
.ucard .udate .udays{font-weight:500;color:var(--muted);letter-spacing:0;text-transform:none;margin-left:6px}
.ucard.past .udate{color:var(--warning)}
.ucard .ukind{display:inline-block;margin-top:10px;font-family:Montserrat;font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;border-radius:9999px;padding:4px 11px}
.ucard .ukind.hearing{background:color-mix(in srgb,var(--brand) 10%,transparent);color:var(--brand);border:1px solid color-mix(in srgb,var(--brand) 25%,transparent)}
.ucard .ukind.deadline{background:color-mix(in srgb,var(--warning) 10%,transparent);color:var(--warning);border:1px solid color-mix(in srgb,var(--warning) 30%,transparent)}
.ucard .ulabel{margin-top:10px;font-size:13.5px;line-height:1.45;color:var(--dark);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.ucard .usub2{margin-top:4px;font-size:13px;color:var(--muted)}

/* accountability ledger */
.ledger-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:16px;margin-top:36px}
.lstat{border:1px solid var(--border);border-radius:16px;background:var(--white);padding:24px;transition:.15s}
.lstat:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent);box-shadow:0 8px 24px color-mix(in srgb,var(--brand) 5%,transparent)}
.lstat .num{font-family:Montserrat;font-size:44px;font-weight:700;line-height:1;color:var(--brand)}
.lstat.red .num{color:var(--danger)}
.lstat.orange .num{color:var(--warning)}
.lstat.green .num{color:var(--success)}
.lstat .lbl{margin-top:8px;font-size:14px;color:var(--muted)}
.authchart{margin-top:24px;border:1px solid var(--border);border-radius:16px;background:var(--white);padding:24px 28px}
.authchart h4{font-family:Montserrat;font-size:13px;font-weight:600;letter-spacing:.04em;color:var(--dark)}
.authchart .csub{font-size:12.5px;color:var(--muted);margin-top:4px;margin-bottom:20px}
.abar{display:grid;grid-template-columns:minmax(88px,168px) 1fr 28px;align-items:center;gap:14px;width:calc(100% + 20px);margin:3px -10px;padding:8px 10px;border:0;border-radius:10px;background:none;font:inherit;cursor:pointer;transition:background .12s}
.abar:hover{background:var(--brand-lite)}
.abar.active{background:color-mix(in srgb,var(--brand) 10%,transparent);box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--brand) 40%,transparent)}
.abar.active .an{color:var(--brand);font-weight:600}
.abar .track,.abar .fill,.abar .an,.abar .av{display:block}
.authchart .cnote{margin-top:14px;font-size:12.5px;color:var(--muted)}
.tchip .tn{margin-left:6px;font-size:11px;font-weight:600;opacity:.7}
.nj-topics{margin-top:28px}
.nj-topics .tchip{background:transparent;border-color:color-mix(in srgb,var(--white) 30%,transparent);color:var(--white)}
.nj-topics .tchip:hover{border-color:color-mix(in srgb,var(--white) 70%,transparent)}
.nj-topics .tchip.active{background:var(--white);border-color:var(--white);color:var(--brand);font-weight:600}
.nj .njtopic{margin-top:6px;font-size:12px;color:color-mix(in srgb,var(--white) 72%,transparent)}
.nj-topics + .njgrid{margin-top:20px}
.abar .an{font-size:13px;color:var(--dark);text-align:right;line-height:1.3}
.abar .track{height:14px;background:var(--brand-lite);border-radius:9999px;overflow:hidden}
.abar .fill{height:100%;background:var(--brand);border-radius:9999px;min-width:14px}
.abar .av{font-family:Montserrat;font-size:13px;font-weight:600;color:var(--brand);text-align:right}
.ledger-list{margin-top:24px}
/* keyboard focus: one visible ring everywhere (white on the brand-blue section) */
:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
.notable :focus-visible,.cta :focus-visible{outline-color:var(--white)}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.skip{position:absolute;left:-9999px;top:8px;z-index:200;background:var(--white);color:var(--brand);border:1px solid var(--brand);border-radius:9999px;padding:10px 18px;font-family:Montserrat;font-size:13px;font-weight:600}
.skip:focus{left:16px}
/* page-wide search */
.gsearch{padding:32px 0 40px}
.gs-label{display:block;font-family:Montserrat;font-size:13px;font-weight:600;color:var(--dark);margin-bottom:10px}
.gs-row{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.gs-row .search{flex:1 1 320px;max-width:560px;min-height:48px}
.gs-clear{font-family:Montserrat;font-size:12px;font-weight:600;letter-spacing:.05em;min-height:44px;padding:0 16px;border:1px solid var(--border);background:var(--white);color:var(--muted);border-radius:9999px;cursor:pointer}
.gs-clear:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent);color:var(--brand)}
.gs-summary{margin-top:12px;font-size:14px;color:var(--muted);min-height:21px}
.gs-summary b{color:var(--dark);font-weight:600}
.njempty{margin-top:36px;color:color-mix(in srgb,var(--white) 85%,transparent);font-size:15px}
/* case card footer row + copy-link controls */
.case-actions{margin-top:16px;display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.case-actions .toggle{margin-top:0}
.dlink{display:inline-flex;align-items:center;min-height:32px}
.dpast{color:var(--danger);font-weight:500}
/* long timelines open on the orders that carry a summary */
.timeline.folded .trow.proc{display:none}
.tl-more{margin:8px 0 0 120px;font-family:Montserrat;font-size:12px;font-weight:600;letter-spacing:.05em;color:var(--brand);background:none;border:1px solid var(--border);border-radius:9999px;cursor:pointer;min-height:40px;padding:0 16px}
.tl-more:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent)}
@media(max-width:640px){.tl-more{margin-left:0}}
.ledger-count{margin-top:24px;font-size:13px;color:var(--muted)}
.ledger-count b{color:var(--dark);font-weight:600}
.ledger-count + .ledger-list{margin-top:12px}
.ledger-more{margin-top:20px;display:flex;justify-content:center}
.ledger-more[hidden]{display:none}
.ledger-more .btn{cursor:pointer;font-family:Montserrat}
.dcard{border:1px solid var(--border);border-radius:16px;background:var(--white);padding:22px 24px;margin-bottom:16px;transition:.15s}
.dcard:hover{border-color:color-mix(in srgb,var(--brand) 40%,transparent);box-shadow:0 8px 24px color-mix(in srgb,var(--brand) 5%,transparent)}
.dcard-head{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;flex-wrap:wrap-reverse}
.dtext{font-size:15px;color:var(--dark);line-height:1.5;max-width:760px;flex:1 1 320px}
.dpill{font-family:Montserrat;font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;border-radius:9999px;padding:6px 13px;white-space:nowrap}
.dpill.overdue,.dpill.missed{background:color-mix(in srgb,var(--danger) 9%,transparent);color:var(--danger);border:1px solid color-mix(in srgb,var(--danger) 28%,transparent)}
.dpill.due-soon{background:color-mix(in srgb,var(--warning) 10%,transparent);color:var(--warning);border:1px solid color-mix(in srgb,var(--warning) 30%,transparent)}
.dpill.upcoming{background:color-mix(in srgb,var(--brand) 10%,transparent);color:var(--brand);border:1px solid color-mix(in srgb,var(--brand) 25%,transparent)}
.dpill.complied{background:color-mix(in srgb,var(--success) 10%,transparent);color:var(--success);border:1px solid color-mix(in srgb,var(--success) 30%,transparent)}
.dpill.ongoing{background:var(--brand-lite);color:var(--muted);border:1px solid var(--border)}
.dmeta{margin-top:14px;display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;font-size:13px;color:var(--muted)}
.dmeta b{color:var(--dark);font-weight:500}
.authchip{font-family:Montserrat;font-size:11px;font-weight:600;letter-spacing:.06em;border-radius:9999px;padding:4px 12px;background:color-mix(in srgb,var(--brand) 8%,transparent);border:1px solid color-mix(in srgb,var(--brand) 20%,transparent);color:var(--brand);white-space:normal;max-width:100%;line-height:1.45}
.dmeta .dcase{font-style:italic}
.ledger-note{margin-top:20px;font-size:13px;color:var(--muted);max-width:820px;border-left:3px solid var(--border);padding-left:16px;font-style:italic}
@media(prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
.totop{position:fixed;right:20px;bottom:20px;z-index:70;width:48px;height:48px;border-radius:999px;background:#fff;border:1px solid var(--border);display:flex;align-items:center;justify-content:center;color:var(--dark);cursor:pointer;box-shadow:0 6px 20px rgba(26,28,28,.14);transition:border-color .15s,color .15s}
.totop:hover{border-color:var(--brand);color:var(--brand)}
.totop[hidden]{display:none}
.totop svg{width:20px;height:20px}
.dcard{scroll-margin-top:76px}
.case{scroll-margin-top:76px}
.case.flash{border-color:var(--brand);box-shadow:0 0 0 3px color-mix(in srgb,var(--brand) 15%,transparent)}
.dlink{font-size:12px;color:var(--muted);white-space:nowrap}
.dlink:hover{color:var(--brand)}
.dcard.flash{border-color:var(--brand);box-shadow:0 0 0 3px color-mix(in srgb,var(--brand) 15%,transparent)}
.dnote{margin-top:12px;font-size:13.5px;color:var(--muted);max-width:760px;border-left:3px solid var(--border);padding-left:14px}
.devents{margin-top:12px}
.devent{font-size:13.5px;color:var(--dark);border-left:3px solid color-mix(in srgb,var(--brand) 40%,transparent);background:var(--brand-lite);border-radius:0 10px 10px 0;padding:10px 14px;margin-top:8px;max-width:760px}
.devent b{font-family:Montserrat;font-size:11px;font-weight:700;letter-spacing:.1em;color:var(--brand)}

/* precedent feed — brand section */
.notable{background:var(--brand)}
.notable .eyebrow{color:var(--lav-text)}
.notable .h2{color:var(--white)}
.notable .h2 .accent{color:var(--lav-text)}
.notable .lead{color:color-mix(in srgb,var(--white) 80%,transparent)}
.njgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr));gap:20px;margin-top:36px}
.nj{border:1px solid color-mix(in srgb,var(--white) 10%,transparent);background:color-mix(in srgb,var(--white) 4%,transparent);border-radius:24px;padding:24px}
.nj .njdate{font-family:Montserrat;font-size:11px;font-weight:700;letter-spacing:.15em;color:var(--lav-text)}
.nj h4{color:var(--white);font-size:16px;font-weight:600;margin-top:8px;line-height:1.4}
.nj p{color:color-mix(in srgb,var(--white) 80%,transparent);font-size:14px;margin-top:8px}
.nj a{color:var(--lav-text);font-size:13px;display:inline-block;margin-top:12px}

/* final CTA — brand section */
.cta-final{background:var(--brand)}
.cta-final .eyebrow{color:var(--lav-text)}
.cta-final .h2{color:var(--white)}
.cta-final .h2 .accent{color:var(--lav-text)}
.cta-final .lead{color:color-mix(in srgb,var(--white) 80%,transparent)}
.btn-inv{background:var(--white);color:var(--brand);border:none}
.btn-inv:hover{background:color-mix(in srgb,var(--white) 90%,transparent)}
.btn-ghost{background:transparent;color:var(--white);border:1px solid color-mix(in srgb,var(--white) 30%,transparent)}
.btn-ghost:hover{border-color:color-mix(in srgb,var(--white) 60%,transparent)}

/* watchlist */
.wgrid{margin-top:36px;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr));gap:16px}
.wcard{border:1px solid var(--border);border-radius:16px;background:var(--white);padding:24px}
.wcard .wc-cases{font-family:Montserrat;font-size:14px;font-weight:600;line-height:1.5}
.wcard .wc-why{margin-top:8px;font-size:13px;color:var(--muted)}
.sitehead{position:sticky;top:0;z-index:60;border-bottom:1px solid var(--border);background:var(--white)}
.hd{display:flex;align-items:center;justify-content:space-between;height:64px}
.hd-left{display:flex;align-items:center;gap:16px;min-width:0}
.hd-home{display:inline-flex}
.hd-logo{width:188px;height:auto;display:block}
.hd-label{font-family:Montserrat;font-size:10.5px;font-weight:600;letter-spacing:.2em;text-transform:uppercase;color:var(--muted);border-left:1px solid var(--border);padding-left:16px}
.hd-nav{display:flex;align-items:center;gap:2px}
.hd-nav a{font-family:Montserrat;font-size:13px;font-weight:600;color:var(--muted);text-decoration:none;padding:8px 12px;border-radius:9999px;white-space:nowrap;transition:color .12s,background .12s}
.hd-nav a:hover{color:var(--brand);text-decoration:none}
.hd-nav a.on,.jumpnav .jn.on{color:var(--brand);background:rgba(71,54,254,.08)}
.hd-nav a .n{font-size:11px}
@media(max-width:1150px){.hd-label{display:none}}
/* below 1024px the full menu does not fit beside the logo: the jumpnav strip takes over */
@media(max-width:1023px){.sitehead{position:static}.hd-nav{display:none}.hd-logo{width:180px}}
footer{border-top:1px solid var(--border);background:var(--white)}
.ft{padding-top:56px;padding-bottom:28px;font-size:14px;color:var(--muted)}
.ft-top{display:flex;justify-content:space-between;align-items:flex-start;gap:40px;flex-wrap:wrap}
.ft-brand{max-width:470px}
.ft-brand .ft-logo{width:220px;height:auto;display:block}
.ft-mission{margin-top:18px;font-size:15px;line-height:1.65;color:var(--muted)}
.ft-mission b{color:var(--dark);font-weight:700}
.ft-eyebrow{font-family:Montserrat;font-size:11px;font-weight:600;letter-spacing:.25em;text-transform:uppercase;color:var(--muted)}
.ft-social{display:flex;gap:12px;margin-top:16px}
.ft-social a{display:inline-flex;align-items:center;justify-content:center;width:48px;height:48px;border:1px solid var(--border);border-radius:999px;color:var(--dark);transition:border-color .15s,color .15s}
.ft-social a:hover,.ft-social a:focus-visible{border-color:var(--brand);color:var(--brand)}
.ft-social svg{width:20px;height:20px}
.ft-note{margin-top:36px;max-width:820px;font-size:13px;line-height:1.6}
.ft-bottom{margin-top:28px;padding-top:22px;border-top:1px solid var(--border)}
.ft-bottom .copyright{font-size:14px;color:var(--muted)}
.ft-bottom .tag-line{margin-top:10px;font-size:12px;line-height:1.6;color:var(--muted)}
.ft-privacy{margin-top:10px;max-width:820px;font-size:13px;line-height:1.6;color:var(--muted)}
.ft-privacy b{color:var(--dark);font-weight:600}
.ft-privacy a{color:var(--brand);text-decoration:underline;text-underline-offset:2px}
</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>

<button class="totop" id="toTop" type="button" aria-label="Back to top" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="18 15 12 9 6 15"/></svg></button>

<header class="sitehead">
  <div class="wrap hd">
    <div class="hd-left">
      <a class="hd-home" href="https://crashfreeindia.org" target="_blank" rel="noopener" aria-label="Crashfree India home"><img class="hd-logo" src="data:image/svg+xml;base64,__LOGOBLUE__" alt="Crashfree India" width="188" height="26"></a>
      <div class="hd-label">Court Watch</div>
    </div>
    <nav class="hd-nav" aria-label="Page sections">
      <a class="jn" data-nav="ledger" href="#ledger">Ledger <span class="n" data-n="ledger"></span></a>
      <a class="jn" data-nav="docket" href="#docket">PIL &amp; Writs <span class="n" data-n="pil"></span></a>
      <a class="jn" data-nav="suo-motu" href="#suo-motu">Suo Motu <span class="n" data-n="suo"></span></a>
      <a class="jn" data-nav="appeals" href="#appeals">Appeals <span class="n" data-n="app"></span></a>
      <a class="jn" data-nav="high-courts" href="#high-courts">High Courts <span class="n" data-n="hc"></span></a>
      <a class="jn" data-nav="precedents" href="#precedents">Precedents <span class="n" data-n="nj"></span></a>
      <a class="jn" data-nav="watchlist" href="#watchlist">Watchlist</a>
    </nav>
  </div>
</header>

<main id="main">

<section class="hero">
  <div class="glow" aria-hidden="true"></div>
  <div class="wrap">
    <span class="eyebrow">Litigation Tracker · Supreme Court and High Courts</span>
    <h1>Road safety in the<br><span class="accent">Supreme Court<br>and High Courts.</span></h1>
    <p class="lead">Every systemic road-safety case before the Supreme Court, tracked order by order: public interest litigation, suo motu matters and appeals that produced nationwide directions, alongside the judgments that set precedent for crash victims. Plus a short, hand-picked list of matters the High Courts took up on their own motion.</p>
    <p class="meta">Last refreshed <b id="last-refresh"></b> · Source: Indian Kanoon (Supreme Court judgments and daily orders, High Court orders where it carries them) · Refreshes automatically every Tuesday</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="#ledger">See what's come due
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14"/><path d="m19 12-7 7-7-7"/></svg></a>
      <a class="btn btn-secondary" href="#docket">Browse the docket
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg></a>
    </div>
    <div class="stats" id="stats"></div>
  </div>
</section>

<nav class="jumpnav" aria-label="Sections">
  <div class="wrap">
    <a class="jn" data-nav="ledger" href="#ledger">Ledger <span class="n" data-n="ledger"></span></a>
    <a class="jn" data-nav="docket" href="#docket">PIL &amp; Writs <span class="n" data-n="pil"></span></a>
    <a class="jn" data-nav="suo-motu" href="#suo-motu">Suo Motu <span class="n" data-n="suo"></span></a>
    <a class="jn" data-nav="appeals" href="#appeals">Appeals <span class="n" data-n="app"></span></a>
      <a class="jn" data-nav="high-courts" href="#high-courts">High Courts <span class="n" data-n="hc"></span></a>
    <a class="jn" data-nav="precedents" href="#precedents">Precedents <span class="n" data-n="nj"></span></a>
    <a class="jn" data-nav="watchlist" href="#watchlist">Watchlist</a>
  </div>
</nav>

<section class="upcoming" id="upcoming" hidden>
  <div class="wrap">
    <div class="uhead">
      <span class="eyebrow">Coming up</span>
      <span class="usub">Hearings and court-set deadlines in the next 90 days</span>
    </div>
    <div class="utrack" id="utrack"></div>
  </div>
</section>

<section class="gsearch" id="find" role="search">
  <div class="wrap">
    <label class="gs-label" for="gsearch">Search the tracker</label>
    <div class="gs-row">
      <input class="search" id="gsearch" type="search" placeholder="Search cases, directions and judgments…" autocomplete="off" data-q>
      <button class="gs-clear" id="gs-clear" type="button" hidden>Clear search</button>
    </div>
    <p class="gs-summary" id="gs-summary" aria-live="polite"></p>
  </div>
</section>

<section class="sect bg-lite" id="ledger">
  <div class="wrap">
    <span class="eyebrow">Accountability Ledger</span>
    <h2 class="h2">What the Court ordered.<br><span class="accent">What's come due.</span></h2>
    <p class="lead">The Supreme Court doesn't just decide road-safety cases — it hands the government dated deadlines. This ledger extracts each direction, names the duty-bearer, and converts the granted time into a calendar date, so the question becomes simple: has the deadline passed?</p>
    <div class="ledger-stats" id="ledger-stats"></div>
    <p class="ledger-note">"Deadline passed" means the date the Court set has gone by with compliance not confirmed on the orders we track — not a finding of government failure. "Non-compliance recorded" is used only where a later order of the Court itself notes the direction was not met (as with the National Road Safety Board). Every direction links to its source order.</p>
    <div class="authchart">
      <h4>Court-ordered obligations, by duty-bearer</h4>
      <div class="csub">Who the Supreme Court is currently holding to a deadline on road safety. A direction addressed to more than one body counts once under each, so the bars add up to more than the <span id="auth-total"></span> directions tracked. Select a bar to filter the list below.</div>
      <div id="auth-bars" role="group" aria-label="Filter directions by duty-bearer"></div>
      <p class="cnote" id="auth-other" hidden></p>
    </div>
    <div class="filters" id="ledger-filters">
      <button class="fbtn active" data-lstatus="all">All directions</button>
      <button class="fbtn" data-lstatus="overdue">Deadline passed</button>
      <button class="fbtn" data-lstatus="due-soon">Due within 90 days</button>
      <button class="fbtn" data-lstatus="upcoming">Upcoming</button>
      <button class="fbtn" data-lstatus="complied">Complied</button>
      <button class="fbtn" data-lstatus="ongoing">Ongoing</button>
    </div>
    <p class="ledger-count" id="ledger-count" aria-live="polite"></p>
    <div class="ledger-list" id="ledger-list"></div>
    <div class="ledger-more" id="ledger-more" hidden>
      <button class="btn btn-secondary" id="ledger-toggle" type="button" aria-expanded="false" aria-controls="ledger-list"></button>
    </div>
  </div>
</section>

<section class="sect" id="docket">
  <div class="wrap">
    <span class="eyebrow">The Docket · 01</span>
    <h2 class="h2">Public interest litigation<br><span class="accent">that built road-safety law.</span></h2>
    <p class="lead">Original-jurisdiction petitions — Article 32 writs where citizens, doctors and NGOs moved the Court and the Court kept the file open until systems changed.</p>
    <div class="filters">
      <button class="fbtn active" data-status="all">All cases</button>
      <button class="fbtn" data-status="pending">Pending</button>
      <button class="fbtn" data-status="monitoring">Compliance monitoring</button>
      <button class="fbtn" data-status="disposed">Disposed</button>
      <label class="sr-only" for="search">Search cases, directions and judgments</label>
      <input class="search" id="search" type="search" placeholder="Search cases, directions and judgments…" autocomplete="off" data-q>
    </div>
    <div class="tchips" id="theme-chips"></div>
    <p class="fnote">Status and topic filters apply across all the docket sections below. Search covers the whole page: directions, cases and judgments.</p>
    <div class="group-top" style="margin-top:36px"><div></div><div class="gcount"><div class="num" id="count-pil"></div><div class="lbl">petitions</div></div></div>
    <div class="case-list" id="list-pil"></div>
  </div>
</section>

<section class="sect bg-lite" id="suo-motu">
  <div class="wrap">
    <div class="group-top">
      <div style="max-width:760px">
        <span class="eyebrow">The Docket · 02</span>
        <h2 class="h2">When the Court acts<br><span class="accent">on its own motion.</span></h2>
        <p class="lead">Suo motu writ petitions — no petitioner, no filing. The Court read the news, registered a case and summoned the state. The rarest and fastest-moving instrument on this docket.</p>
      </div>
      <div class="gcount"><div class="num" id="count-suo"></div><div class="lbl">suo motu matters</div></div>
    </div>
    <div class="case-list" id="list-suo"></div>
  </div>
</section>

<section class="sect" id="appeals">
  <div class="wrap">
    <div class="group-top">
      <div style="max-width:760px">
        <span class="eyebrow">The Docket · 03</span>
        <h2 class="h2">Appeals that ended<br><span class="accent">as nationwide directions.</span></h2>
        <p class="lead">Appellate matters — individual disputes the Court used to fix the system: Constitution Bench references, appeals with directions binding every state, tribunal and insurer.</p>
      </div>
      <div class="gcount"><div class="num" id="count-app"></div><div class="lbl">appeals &amp; references</div></div>
    </div>
    <div class="case-list" id="list-app"></div>
  </div>
</section>

<section class="sect bg-lite" id="high-courts">
  <div class="wrap">
    <div class="group-top">
      <div style="max-width:760px">
        <span class="eyebrow">The Docket · 04 · High Courts</span>
        <h2 class="h2">When a High Court acts<br><span class="accent">on its own motion.</span></h2>
        <p class="lead">High Courts also take up road deaths without waiting for a petition, and they can call a State's own officers to answer hearing after hearing. This section follows a short, hand-picked list of such suo motu matters, and a few petitions that a High Court widened on its own. It is not a survey of every High Court.</p>
      </div>
      <div class="gcount"><div class="num" id="count-hc"></div><div class="lbl">High Court matters</div></div>
    </div>
    <p class="ledger-note">What each High Court asked for is listed on its case below, with the date it set. These directions are not counted in the Accountability Ledger above, which covers the Supreme Court only. "Deadline passed" means the same here as there: the date has gone by and the orders we hold do not record compliance. It is not a finding that the government failed.</p>
    <div class="case-list" id="list-hc"></div>
  </div>
</section>

<section class="sect notable" id="precedents">
  <div class="wrap">
    <span class="eyebrow">Precedent Feed</span>
    <h2 class="h2">Judgments that set the rules<br><span class="accent">for every crash victim.</span></h2>
    <p class="lead">Not systemic monitoring cases — the rulings every Motor Accident Claims Tribunal, insurer and claimant lawyer works from: compensation method, insurer liability, licence law and sentencing.</p>
    <div class="tchips nj-topics" id="nj-topics" role="group" aria-label="Filter judgments by topic"></div>
    <div class="njgrid" id="nj-grid"></div>
  </div>
</section>

<section class="sect" id="watchlist">
  <div class="wrap">
    <span class="eyebrow">Watchlist</span>
    <h2 class="h2">Reviewed and set aside<br><span class="accent">— for now.</span></h2>
    <p class="lead">Matters that surfaced in the weekly sweep but sit outside the inclusion rule. They stay on watch; a systemic turn moves them onto the docket.</p>
    <div class="wgrid" id="watch-grid"></div>
  </div>
</section>

<section class="sect cta-final">
  <div class="wrap">
    <span class="eyebrow">Use this tracker</span>
    <h2 class="h2">Data is leverage.<br><span class="accent">Put it in your next representation.</span></h2>
    <p class="lead">Every case, order and deadline here links to its source text on Indian Kanoon. The full dataset is open — cite it in filings and letters, embed it, build on it.</p>
    <div class="cta-row">
      <a class="btn btn-inv" href="data.json" download="sc-road-safety-tracker.json">Download the data (JSON)
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14"/><path d="m19 12-7 7-7-7"/></svg></a>
      <a class="btn btn-ghost" href="https://github.com/DeepanshuCFI/sc-litigation-tracker" target="_blank" rel="noopener">Source &amp; methodology
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg></a>
    </div>
  </div>
</section>

</main>

<footer>
  <div class="wrap ft">
    <div class="ft-top">
      <div class="ft-brand">
        <img class="ft-logo" src="data:image/svg+xml;base64,__LOGOBLUE__" alt="Crashfree India" width="220" height="30">
        <p class="ft-mission">A bold initiative by <b>Cars24</b> and the <b>Indian Road Safety Council</b> to create a safer mobility ecosystem across India.</p>
      </div>
      <div class="ft-follow">
        <div class="ft-eyebrow">Follow the movement</div>
        <div class="ft-social">
          <a href="https://www.instagram.com/crashfreeindia/" target="_blank" rel="noopener" aria-label="Crashfree India on Instagram"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="5" ry="5"/><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"/><line x1="17.5" y1="6.5" x2="17.51" y2="6.5"/></svg></a>
          <a href="https://x.com/CrashfreeIndia" target="_blank" rel="noopener" aria-label="Crashfree India on X"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 4s-.7 2.1-2 3.4c1.6 10-9.4 17.3-18 11.6 2.2.1 4.4-.6 6-2C3 15.5.5 9.6 3 5c2.2 2.6 5.6 4.1 9 4-.9-4.2 4-6.6 7-3.8 1.1 0 3-1.2 3-1.2z"/></svg></a>
          <a href="https://www.linkedin.com/company/crashfree-india" target="_blank" rel="noopener" aria-label="Crashfree India on LinkedIn"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/></svg></a>
          <a href="https://www.youtube.com/@CrashfreeIndia" target="_blank" rel="noopener" aria-label="Crashfree India on YouTube"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 17a24.12 24.12 0 0 1 0-10 2 2 0 0 1 1.4-1.4 49.56 49.56 0 0 1 16.2 0A2 2 0 0 1 21.5 7a24.12 24.12 0 0 1 0 10 2 2 0 0 1-1.4 1.4 49.55 49.55 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/><path d="m10 15 5-3-5-3z"/></svg></a>
        </div>
      </div>
    </div>
    <p class="ft-note">Order gists are working summaries prepared for advocacy tracking, not legal advice and not court records. Full text of every order is linked to Indian Kanoon. Case discovery runs weekly across judgments and daily orders; newly filed systemic matters are flagged automatically. Inclusion rule: systemic relief in — individual compensation appeals out, unless they set precedent (those join the precedent feed). A deadline shown as passed means no compliance order has been recorded yet — it is not, by itself, a finding that any authority failed.</p>
    <div class="ft-bottom">
      <div class="copyright">© 2026 Crashfree India. All rights reserved.</div>
      <p class="ft-privacy"><b>Privacy:</b> this site uses Google Analytics, which sets cookies, to count visits and see how the page is used. We do not ask for your name or contact details here. You can block cookies in your browser and the site will still work. <a href="https://crashfreeindia.org/privacy-policy" target="_blank" rel="noopener">Read our privacy policy</a></p>
      <div class="tag-line">Source: Supreme Court judgments &amp; daily orders and High Court orders via Indian Kanoon; an order added by hand names its source · Refreshed automatically every Tuesday · Independently compiled in good faith — errors possible, corrections welcome at <a href="mailto:info@crashfreeindia.org">info@crashfreeindia.org</a> · Not affiliated with the Supreme Court of India, any High Court or any government body</div>
    </div>
  </div>
</footer>

<script id="data" type="application/json">__DATA__</script>
<script>
const DB = JSON.parse(document.getElementById('data').textContent);
const $ = s => document.querySelector(s);
const fmt = d => d ? new Date(d+'T00:00:00').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}) : '—';

// classification
// A case with no court named is a Supreme Court case. High Court cases have
// their own section and stay out of every Supreme Court count on the page.
const isHC = c => !/supreme court/i.test(c.court || 'Supreme Court of India');
const SC_CASES = DB.cases.filter(c => !isHC(c));
const HC_CASES = DB.cases.filter(isHC);
const isSuo = c => /suo motu/i.test(c.case_type||'');
// appeals outrank the writ keyword: "Civil Appeal (from writ petition...)" is an appeal
const isApp = c => !isSuo(c) && /appeal|slp|special leave|reference/i.test(c.case_type||'');
const isPil = c => !isSuo(c) && !isApp(c) && /pil|writ|implementation/i.test(c.case_type||'');
const typeChip = c => {
  const t = c.case_type||'';
  if (/suo motu/i.test(t)) return 'Suo Motu';
  if (/pil/i.test(t)) return 'PIL';
  if (/constitution bench|reference/i.test(t)) return 'Reference';
  if (/slp|special leave/i.test(t)) return 'SLP';
  if (/appeal/i.test(t)) return 'Appeal';
  return 'Writ';
};

// hero stats
const live = SC_CASES.filter(c=>c.status==='pending').length;
const mon  = SC_CASES.filter(c=>c.status==='monitoring').length;
const disp = SC_CASES.filter(c=>c.status==='disposed').length;
const orders = SC_CASES.reduce((n,c)=>n+c.order_count,0);
$('#last-refresh').textContent = fmt(DB.meta.built);
// stroke icon set (lucide-style) for stat-tile chips — the CFI People pattern
const ICONS = {
  scale:'<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
  hourglass:'<path d="M5 22h14"/><path d="M5 2h14"/><path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22"/><path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2"/>',
  eye:'<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
  check:'<path d="M21.801 10A10 10 0 1 1 17 3.335"/><path d="m9 11 3 3L22 4"/>',
  file:'<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
  bookmark:'<path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16Z"/>',
  clipboard:'<rect x="8" y="2" width="8" height="4" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/>',
  alert:'<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  clock:'<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
  done:'<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
};
const chip = (icon,tone)=>`<div class="ic ic-${tone}" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS[icon]}</svg></div>`;
// (the hero tiles are filled in further down, once the ledger's numbers exist)

// ===== Accountability Ledger =====
// the ledger is the Supreme Court's; a High Court's directions sit on its case
const DIRS = (DB.directions || []).filter(d => !isHC(d));
const HC_DIRS = (DB.directions || []).filter(isHC);
const SMETA = {
  overdue:   {label:'Deadline passed',          cls:'overdue',  rank:0},
  missed:    {label:'Non-compliance recorded',  cls:'missed',   rank:0},
  'due-soon':{label:'Due within 90 days',       cls:'due-soon', rank:1},
  upcoming:  {label:'Upcoming',                 cls:'upcoming', rank:2},
  complied:  {label:'Complied',                 cls:'complied', rank:3},
  ongoing:   {label:'Ongoing / recurring',      cls:'ongoing',  rank:4},
};
const escHtml = t => String(t).replace(/[&<>"]/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]));
// how far a direction is from the date the Court set, in plain words
function dueDistance(d){
  if(!d.due || d._st==='complied' || d._st==='ongoing') return '';
  const todayIST = new Date(Date.now() + 330*60000).toISOString().slice(0,10);
  const days = Math.round((Date.parse(todayIST) - Date.parse(d.due))/86400000);
  if(days <= 0){
    const n = -days;
    return ` · ${n===0 ? 'today' : n===1 ? 'tomorrow' : 'in '+n+' days'}`;
  }
  const months = Math.floor(days/30.4375);
  const txt = days < 60 ? `${days} day${days===1?'':'s'} past`
            : months < 24 ? `${months} months past`
            : `over ${Math.floor(months/12)} years past`;
  return ` · <span class="dpast">${txt}</span>`;
}
function dirMatches(d){
  if(!fText) return true;
  const hay = [d.directive, d.authority, d.case_title, d.theme, d.granted, d.status_note,
    ...(d.compliance_events||[]).map(e=>e.note)].join(' ').toLowerCase();
  return hay.includes(fText);
}
function dstatus(d){
  if(d.status) return d.status;              // missed / complied / ongoing set explicitly
  if(!d.due) return 'ongoing';
  // anchor "today" to IST — the deadlines are Indian court deadlines, and a
  // viewer's local timezone shouldn't change which side of due a direction sits
  const todayIST = new Date(Date.now() + 330*60000).toISOString().slice(0,10);
  const days = Math.round((Date.parse(d.due) - Date.parse(todayIST))/86400000);
  if(days < 0) return 'overdue';
  if(days <= 90) return 'due-soon';
  return 'upcoming';
}
DIRS.forEach(d => d._st = dstatus(d));
HC_DIRS.forEach(d => d._st = dstatus(d));

// stat strip
const nOver = DIRS.filter(d=>d._st==='overdue'||d._st==='missed').length;
const nSoon = DIRS.filter(d=>d._st==='due-soon').length;
const nDone = DIRS.filter(d=>d._st==='complied').length;
$('#ledger-stats').innerHTML = [
  [DIRS.length,'directions tracked','','clipboard','blue'],
  [nOver,'deadline passed','red','alert','red'],
  [nSoon,'due within 90 days','orange','clock','orange'],
  [nDone,'confirmed complied','green','done','green'],
].map(([n,l,c,i,t])=>`<div class="lstat ${c}">${chip(i,t)}<div class="num">${n}</div><div class="lbl">${l}</div></div>`).join('');

// Hero tiles: what has come due first, then the size of the record. The first
// tile counts every date that has gone by without compliance on the record;
// the second says how many of those the Court itself has recorded as not met,
// so the larger number is never read as a count of proven failures.
const nMissed = DIRS.filter(d=>d._st==='missed').length;
$('#stats').innerHTML = [
  [nOver,'court deadlines passed, compliance not confirmed','red','alert','red','overdue'],
  [nMissed,'of those recorded by the Court as not met','red','alert','red','overdue'],
  [nDone,'directions confirmed complied','green','done','green','complied'],
  [SC_CASES.length,`systemic cases tracked · ${live} pending, ${mon} monitored`,'','scale','blue',null],
  [orders,'orders indexed','','file','blue',null],
  [DB.notable_judgments.length,'precedent judgments','','bookmark','blue',null],
].filter(r => !(r[1].startsWith('of those') && !r[0])).map(([n,l,c,i,t,ls])=> ls
  ? `<a class="stat" href="#ledger" data-ledger-status="${ls}">${chip(i,t)}<div class="num ${c}">${n}</div><div class="lbl">${l}</div></a>`
  : `<div class="stat">${chip(i,t)}<div class="num ${c}">${n}</div><div class="lbl">${l}</div></div>`).join('');

// Duty-bearer chart (single-hue magnitude). A direction addressed to more than
// one body ("IRDA / MoRTH") binds each of them, so it counts once under each;
// the caption says the bars therefore add up to more than the directions.
// "States / UTs" is one label, not two.
const bodiesOf = d => (d.authority||'').replace('States / UTs','States|UTs').split('/')
  .map(x => x.trim().replace('States|UTs','States / UTs')).filter(Boolean);
const bodyCounts = {};
DIRS.forEach(d => bodiesOf(d).forEach(b => { bodyCounts[b] = (bodyCounts[b]||0) + 1; }));
// bodies named in a single direction share one row, listed by name under the chart
const OTHER = 'Other named bodies';
const singles = Object.keys(bodyCounts).filter(b => bodyCounts[b] === 1).sort();
const otherSet = new Set(singles.length > 2 ? singles : []);
const namesBody = (d, a) => a === OTHER ? bodiesOf(d).some(b => otherSet.has(b)) : bodiesOf(d).includes(a);
const authRows = Object.entries(bodyCounts).filter(([b]) => !otherSet.has(b)).sort((a,b)=>b[1]-a[1]);
if(otherSet.size) authRows.push([OTHER, DIRS.filter(d => namesBody(d, OTHER)).length]);
const authMax = Math.max(...authRows.map(r=>r[1]),1);
$('#auth-total').textContent = DIRS.length;
$('#auth-bars').innerHTML = authRows.map(([a,n])=>`
  <button class="abar" type="button" data-lauth="${a}" aria-pressed="false">
    <span class="an">${a}</span>
    <span class="track"><span class="fill" style="width:${Math.round(n/authMax*100)}%"></span></span>
    <span class="av">${n}</span>
  </button>`).join('');
if(otherSet.size){
  $('#auth-other').textContent = `${OTHER}: ${[...otherSet].join(', ')}.`;
  $('#auth-other').hidden = false;
}

// The ledger opens on a short list: 64 full cards put the docket about 17
// screens down the page. The rest is one click away, and any link to a
// direction further down opens the full list first (see revealHash).
const LEDGER_PREVIEW = 8;
let lStatus='all', lAuth=null, lShowAll=false;
let fStatus='all', fTheme=null, fText='';   // fText is the page-wide search, shared with the docket and precedents
function renderLedger(){
  const inStatusBucket = (st) => lStatus==='all' ? true
    : lStatus==='overdue' ? (st==='overdue'||st==='missed')
    : st===lStatus;
  const rows = DIRS.filter(d=>{
    if(!inStatusBucket(d._st)) return false;
    if(lAuth && !namesBody(d, lAuth)) return false;
    return dirMatches(d);
  }).sort((a,b)=> (SMETA[a._st].rank - SMETA[b._st].rank) || ((a.due||'9999').localeCompare(b.due||'9999')));

  const shown = lShowAll ? rows : rows.slice(0, LEDGER_PREVIEW);
  const filtered = lStatus!=='all' || lAuth || fText;
  $('#ledger-count').innerHTML = !rows.length ? ''
    : `Showing <b>${shown.length}</b> of <b>${rows.length}</b> ${filtered?'matching directions':'directions'}${lAuth?` naming <b>${lAuth===OTHER?'one of the other named bodies':lAuth}</b>`:''} · longest outstanding first`;
  const more = $('#ledger-more'), tog = $('#ledger-toggle');
  more.hidden = rows.length <= LEDGER_PREVIEW;
  tog.textContent = lShowAll ? 'Show fewer' : `Show all ${rows.length} ${filtered?'matching directions':'directions'}`;
  tog.setAttribute('aria-expanded', String(lShowAll));
  $('#ledger-list').innerHTML = rows.length ? shown.map(d=>{
    const m = SMETA[d._st];
    const due = d.due ? `due <b>${fmt(d.due)}</b>` : '<b>no fixed date</b>';
    const link = d.link ? `<a href="${d.link}" target="_blank" rel="noopener">Read order ↗</a>` : '';
    const standing = d.historical ? `<span class="dpill ongoing">Standing since ${(d.order_date||'').slice(0,4)}</span>` : '';
    const events = (d.compliance_events||[]).map(e=>
      `<div class="devent"><b>${fmt(e.date)}</b> — ${e.note}${(e.tid||e.link)?` <a href="${e.tid?`https://indiankanoon.org/doc/${e.tid}/`:e.link}" target="_blank" rel="noopener">order ↗</a>`:''}</div>`).join('');
    const note = d.status_note ? `<div class="dnote">${d.status_note}</div>` : '';
    return `<div class="dcard" id="dir-${d.id}">
      <div class="dcard-head">
        <div class="dtext">${d.directive}</div>
        <span class="dpill ${m.cls}">${m.label}</span>
      </div>
      ${note}${events?`<div class="devents">${events}</div>`:''}
      <div class="dmeta">
        <span class="authchip">${d.authority}</span>
        ${standing}
        <span>Granted <b>${d.granted}</b> · ${due}${dueDistance(d)}</span>
        <span class="dcase">${d.case_title}</span>
        ${link}
        <a class="dlink" href="#dir-${d.id}" data-copy>Copy link</a>
      </div>
    </div>`;
  }).join('') : '<div class="gempty">No directions match the current filters.</div>';
  return rows.length;
}
document.querySelectorAll('#ledger-filters .fbtn').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('#ledger-filters .fbtn').forEach(x=>x.classList.remove('active'));
  b.classList.add('active'); lStatus=b.dataset.lstatus; renderLedger();
}));
document.querySelectorAll('#auth-bars .abar').forEach(b=>b.addEventListener('click',()=>{
  const on=b.classList.contains('active');
  document.querySelectorAll('#auth-bars .abar').forEach(x=>x.classList.remove('active'));
  lAuth = on ? null : b.dataset.lauth; if(!on) b.classList.add('active'); renderLedger();
}));
$('#ledger-toggle').addEventListener('click',()=>{
  lShowAll = !lShowAll; renderLedger();
  if(!lShowAll) $('#ledger-filters').scrollIntoView({block:'start'});
});
renderLedger();

// ===== Coming up (next 90 days) =====
// Hearings come from cases' next_listing (free text, e.g. "17 August 2026 (per
// order of ...)"); deadlines from computed-status ledger directions. Both are
// IST-anchored like the ledger. Unparseable next_listing values simply don't
// appear — the strip hides itself when empty.
const MONTHS_ = {january:1,february:2,march:3,april:4,may:5,june:6,july:7,august:8,september:9,october:10,november:11,december:12};
function parseListing(s){
  const m = (s||'').match(/(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})/);
  if(!m) return null;
  const mo = MONTHS_[m[2].toLowerCase()];
  return mo ? `${m[3]}-${String(mo).padStart(2,'0')}-${String(m[1]).padStart(2,'0')}` : null;
}
(function(){
  const today = new Date(Date.now() + 330*60000).toISOString().slice(0,10);
  const horizon = new Date(Date.parse(today) + 90*86400000).toISOString().slice(0,10);
  const events = [];
  DB.cases.forEach(c => {
    const d = parseListing(c.next_listing);
    if(d && d >= today && d <= horizon)
      events.push({date:d, cid:c.id});
  });
  // one card per date and case: 25 Nov is one hearing plus eleven deadlines in
  // the same matter, and twelve look-alike cards said less than one card does
  const caseById = Object.fromEntries(DB.cases.map(c => [c.id, c]));
  const groups = {};
  const group = (date, cid) => groups[date+'|'+cid] || (groups[date+'|'+cid] = {date, cid, hearing:false, dirs:[]});
  events.forEach(e => { group(e.date, e.cid).hearing = true; });
  DIRS.forEach(x => {
    if(x.due && x.due >= today && x.due <= horizon && !x.status) group(x.due, x.case_id).dirs.push(x);
  });
  const list = Object.values(groups).sort((a,b) => a.date.localeCompare(b.date) || a.cid.localeCompare(b.cid));
  if(!list.length) return;
  const days = d => Math.round((Date.parse(d) - Date.parse(today))/86400000);
  const MAX_CARDS = 6, MAX_LINES = 3;
  document.getElementById('utrack').innerHTML = list.slice(0, MAX_CARDS).map(g => {
    const n = days(g.date);
    const rel = n === 0 ? 'today' : n === 1 ? 'tomorrow' : `in ${n} days`;
    const c = caseById[g.cid] || {};
    const title = c.title || (g.dirs[0] && g.dirs[0].case_title) || '';
    const kinds = (g.hearing ? '<span class="ukind hearing">Hearing</span>' : '')
      + (g.dirs.length ? `<span class="ukind deadline">${g.dirs.length} deadline${g.dirs.length===1?'':'s'}</span>` : '');
    const lines = g.dirs.slice(0, MAX_LINES).map(x =>
      `<li><a href="#dir-${x.id}"><span class="uauth">${x.authority}:</span> ${x.directive}</a></li>`).join('');
    const more = g.dirs.length > MAX_LINES
      ? `<a class="umore" href="#ledger" data-ledger-status="due-soon">See all ${g.dirs.length} in the ledger →</a>` : '';
    return `<div class="ucard">
      <div class="udate">${fmt(g.date)}<span class="udays">· ${rel}</span></div>
      <div class="ukinds">${kinds}</div>
      ${c.id ? `<a class="ucase" href="#case-${c.id}">${title}</a>` : `<span class="ucase">${title}</span>`}
      ${c.case_number && !/verify/i.test(c.case_number) ? `<div class="usub2">${isHC(c) ? c.court+' · ' : ''}${c.case_number}</div>` : (isHC(c) ? `<div class="usub2">${c.court}</div>` : '')}
      ${lines ? `<ul class="udue" aria-label="Deadlines falling due">${lines}</ul>${more}` : ''}
    </div>`;
  }).join('');
  if(list.length > MAX_CARDS)
    document.getElementById('utrack').insertAdjacentHTML('afterend',
      `<p class="umore-dates">${list.length - MAX_CARDS} more date${list.length-MAX_CARDS===1?'':'s'} in the next 90 days: <a href="#ledger" data-ledger-status="due-soon">see the ledger</a>.</p>`);
  document.getElementById('upcoming').hidden = false;
})();

// deep link to a direction or case card (#dir-<id> / #case-<id>) — content
// renders dynamically, so resolve the hash ourselves after first render
// set the ledger's status filter from outside its own buttons
function setLedgerStatus(status, showAll){
  lStatus = status; lAuth = null; if(showAll) lShowAll = true;
  document.querySelectorAll('#ledger-filters .fbtn').forEach(x=>x.classList.toggle('active', x.dataset.lstatus===status));
  document.querySelectorAll('#auth-bars .abar').forEach(x=>x.classList.remove('active'));
  renderLedger(); syncPressed();
}
function revealHash(){
  const h = location.hash;
  if(!(h.startsWith('#dir-') || h.startsWith('#case-'))) return;
  const sel = CSS.escape ? '#'+CSS.escape(h.slice(1)) : h;
  let el = document.querySelector(sel);
  if(!el && h.startsWith('#dir-') && DIRS.some(d => 'dir-'+d.id === h.slice(1))){
    // the direction exists but is filtered out or below the short list
    if(fText) setQuery('');
    setLedgerStatus('all', true);
    el = document.querySelector(sel);
  }
  if(el){
    document.querySelectorAll('.case.flash,.dcard.flash').forEach(x=>x.classList.remove('flash'));
    el.scrollIntoView(); el.classList.add('flash');
  }
}
// "Coming up" deadline cards and permalinks point at #dir-<id> on this same page
window.addEventListener('hashchange', revealHash);
// scroll spy (Parliament Watch pattern): highlight the section in view on both navs
const NAV_IDS = ['ledger','docket','suo-motu','appeals','high-courts','precedents','watchlist'];
function spy(){
  let cur = null;
  for(const id of NAV_IDS){
    const el = document.getElementById(id);
    if(el && el.getBoundingClientRect().top <= 120) cur = id;
  }
  document.querySelectorAll('[data-nav]').forEach(a => a.classList.toggle('on', a.dataset.nav === cur));
}
// back-to-top button: shares the throttled scroll handler
const toTop = document.getElementById('toTop');
toTop.addEventListener('click', () => { window.scrollTo({top:0}); });
function onScroll(){ spy(); toTop.hidden = window.scrollY < 1400; }
let ttPending = null;
window.addEventListener('scroll', () => {
  if(ttPending) return;
  ttPending = setTimeout(() => { ttPending = null; onScroll(); }, 120);
}, {passive:true});
onScroll();

// mobile chip-row right-edge fade: hide once scrolled to the end (Parliament pattern)
const jnav = document.querySelector('.jumpnav'), jwrap = jnav.querySelector('.wrap');
function jfade(){ jnav.classList.toggle('pn-end', jwrap.scrollLeft + jwrap.clientWidth >= jwrap.scrollWidth - 4); }
jwrap.addEventListener('scroll', jfade, {passive:true});
window.addEventListener('resize', jfade, {passive:true});
jfade();

// "See all N in the ledger" on a Coming-up card: show the directions due soon
document.addEventListener('click', e => {
  const a = e.target.closest('[data-ledger-status]');
  if(!a) return;
  if(fText) setQuery('');
  setLedgerStatus(a.dataset.ledgerStatus, true);
});

// Copy link: put the permalink on the clipboard and in the address bar
document.addEventListener('click', e => {
  const a = e.target.closest('a[data-copy]');
  if(!a) return;
  e.preventDefault();
  const hash = a.getAttribute('href');
  history.replaceState(null, '', hash);
  const say = t => { a.textContent = t; setTimeout(() => { a.textContent = 'Copy link'; }, 1800); };
  const url = location.origin + location.pathname + hash;
  if(navigator.clipboard && navigator.clipboard.writeText)
    navigator.clipboard.writeText(url).then(() => say('Link copied'), () => say('Link is in the address bar'));
  else say('Link is in the address bar');
});

// Filters are toggle buttons: tell assistive tech which ones are on. Runs after
// each control's own handler (those fire on the button before the click bubbles here).
function syncPressed(){
  document.querySelectorAll('.fbtn,.tchip,.abar').forEach(b => b.setAttribute('aria-pressed', String(b.classList.contains('active'))));
}
document.addEventListener('click', e => { if(e.target.closest('.fbtn,.tchip,.abar')) syncPressed(); });

// long timelines: reveal or hide the procedural orders
document.addEventListener('click', e => {
  const b = e.target.closest('[data-tlmore]');
  if(!b) return;
  const tl = document.getElementById('tl-'+b.dataset.tlmore);
  const folded = tl.classList.toggle('folded');
  b.setAttribute('aria-expanded', String(!folded));
  b.textContent = folded ? b.dataset.show : 'Hide procedural orders';
});

// sticky nav counts (static totals, independent of filters) — both navs share data-n keys
const setN = (k,v) => document.querySelectorAll(`[data-n="${k}"]`).forEach(e => e.textContent = v);
setN('ledger', DIRS.length);
setN('nj', DB.notable_judgments.length);
setN('pil', SC_CASES.filter(isPil).length);
setN('suo', SC_CASES.filter(isSuo).length);
setN('app', SC_CASES.filter(c=>!isPil(c)&&!isSuo(c)).length);
setN('hc', HC_CASES.length);

// Topic chips: a fixed list (pipeline/auto_curate.py CASE_TOPICS), shown in this
// order. The finer free-form tags stay on each case card and in search.
const TOPIC_ORDER = ["victim compensation", "MACT process", "insurance", "post-crash care", "good samaritan", "highways", "road engineering", "pedestrian safety", "enforcement", "licensing and vehicles", "institutions"];
const topicsOf = c => c.topics || [];
const usedTopics = [...new Set(DB.cases.flatMap(topicsOf))];
const themes = TOPIC_ORDER.filter(t => usedTopics.includes(t)).concat(usedTopics.filter(t => !TOPIC_ORDER.includes(t)).sort());
$('#theme-chips').innerHTML = themes.map(t=>`<button class="tchip" data-theme="${t}">${t}<span class="tn">${DB.cases.filter(c=>topicsOf(c).includes(t)).length}</span></button>`).join('');

const statusLabel = s => s==='pending'?'Pending':s==='monitoring'?'Monitoring':'Disposed';

function matches(c){
  if(fStatus!=='all' && c.status!==fStatus) return false;
  if(fTheme && !topicsOf(c).includes(fTheme)) return false;
  if(fText){
    const hay=(c.title+' '+c.case_number+' '+(c.why_it_matters||'')+' '+(c.latest_development||'')+' '
      +(c.themes||[]).join(' ')+' '+topicsOf(c).join(' ')+' '+c.orders.map(o=>o.gist).join(' ')).toLowerCase();
    if(!hay.includes(fText)) return false;
  }
  return true;
}

function renderCase(c, newSet){
  const majors=c.orders.filter(o=>o.significance==='major');
  const routine=c.orders.length-majors.length;
  // A long timeline opens on the orders that say something: those marked
  // significant or carrying a summary, plus the three most recent. The rest
  // (listings, extensions, exemptions) is one click away.
  const recent = new Set(c.orders.slice(-3).map(o=>o.tid));
  const shownFirst = o => o.significance==='major' || o.gist || recent.has(o.tid);
  const nProc = c.orders.filter(o=>!shownFirst(o)).length;
  const fold = c.orders.length > 12 && nProc > 0;
  const hc = isHC(c);
  const rows=c.orders.slice().reverse().map(o=>`
    <div class="trow ${o.significance==='major'?'major':''}${fold && !shownFirst(o)?' proc':''}">
      <div class="dot"></div>
      <div class="tdate">${fmt(o.date)}</div>
      <div class="tbody">${o.gist?`<span class="gist">${o.gist}</span> `:''}<a href="${o.link}" target="_blank" rel="noopener">Read order ↗</a>${hc && o.manual && o.source?` <span class="osrc">(${o.source})</span>`:''}</div>
    </div>`).join('');
  // A High Court case added after it began has earlier orders nobody has
  // summarised yet. They are not known to be procedural, so do not call them that.
  const showLabel = hc
    ? `Show ${nProc} more order${nProc===1?'':'s'} (not yet summarised)`
    : `Show ${nProc} procedural order${nProc===1?'':'s'} (listings, extensions, exemptions)`;
  const tail = fold
    ? `<button class="tl-more" type="button" data-tlmore="${c.id}" data-show="${showLabel}" aria-expanded="false" aria-controls="tl-${c.id}">${showLabel}</button>`
    : (routine>0 && !hc?`<div class="tmore">${majors.length} orders summarised above are marked significant; the remaining ${routine} are procedural (listings, extensions, exemptions).</div>`:'');
  const dirs = hc ? HC_DIRS.filter(d => d.case_id===c.id)
    .sort((a,b)=>(b.order_date||'').localeCompare(a.order_date||'') || a.id.localeCompare(b.id)) : [];
  const dirBlock = dirs.length ? `<div class="hcdirs"><h4>What the Court asked for, and by when</h4>${dirs.map(d=>{
      const m = SMETA[d._st];
      return `<div class="hcdir" id="dir-${d.id}">
        <div class="dcard-head"><div class="dtext">${d.directive}</div><span class="dpill ${m.cls}">${m.label}</span></div>
        ${d.status_note?`<div class="dnote">${d.status_note}</div>`:''}
        <div class="dmeta"><span class="authchip">${d.authority}</span>
          <span>Ordered <b>${fmt(d.order_date)}</b> · ${d.due?`due <b>${fmt(d.due)}</b>`:'<b>no fixed date</b>'}${dueDistance(d)}</span>
          ${d.link?`<a href="${d.link}" target="_blank" rel="noopener">Read order ↗</a>`:''}</div>
      </div>`;}).join('')}</div>` : '';
  return `<div class="case" id="case-${c.id}" data-id="${c.id}">
    <div class="case-head">
      <h3>${c.title}</h3>
      ${hc?`<span class="chip-court">${c.court}</span>`:''}
      <span class="chip-type">${typeChip(c)}</span>
      ${newSet.has(c.id)?'<span class="badge new">New</span>':''}
      <span class="badge ${c.status}">${statusLabel(c.status)}</span>
      <div class="meta">${/verify/i.test(c.case_number||'')?'':`<b>${c.case_number}</b> · `}${c.case_type} · filed ${c.filed_year} · ${c.order_count} orders on record (${fmt(c.first_order)} → ${fmt(c.latest_order)})${listingMeta(c)}</div>
    </div>
    <p class="why">${c.why_it_matters||''}</p>
    ${c.latest_development?`<div class="latest"><b>Latest development</b>${c.latest_development}</div>`:''}
    ${dirBlock}
    <div class="themes">${(c.themes||[]).map(t=>`<span class="theme">${t}</span>`).join('')}</div>
    <div class="case-actions">
      <button class="toggle" type="button" data-toggle="${c.id}" aria-expanded="false" aria-controls="tl-${c.id}">Show order timeline (${c.order_count}) ▾</button>
      <a class="dlink" href="#case-${c.id}" data-copy>Copy link</a>
    </div>
    <div class="timeline${fold?' folded':''}" id="tl-${c.id}">${rows}${tail}</div>
  </div>`;
}

// "Next listing" is free text taken from the latest order. Once that date has
// gone by with no later order on record, calling it "next" is wrong: say so.
// Only the leading date expression counts ("~September 2026 — ... per the
// 26 May 2026 order" is about September, not May).
function listingPassed(c){
  const head = (c.next_listing||'').split(/ — | \(per /)[0];
  let d = parseListing(head);
  if(!d){
    const m = head.match(/([A-Za-z]+)\s+(\d{4})/), mo = m && MONTHS_[m[1].toLowerCase()];
    if(mo) d = `${m[2]}-${String(mo).padStart(2,'0')}-${new Date(Date.UTC(+m[2], mo, 0)).getUTCDate()}`;
  }
  if(!d) return false;
  const today = new Date(Date.now() + 330*60000).toISOString().slice(0,10);
  return d < today && (c.latest_order||'') < d;
}
function listingMeta(c){
  if(!c.next_listing) return '';
  return listingPassed(c)
    ? ` · Listing date passed: <b>${c.next_listing}</b> · no later order on record yet`
    : ` · Next listing: <b>${c.next_listing}</b>`;
}

function render(){
  const newSet = new Set(DB.new_this_refresh||[]);
  const bySort = (a,b)=>(b.latest_order||'').localeCompare(a.latest_order||'');
  const groups = [
    {list:'#list-pil',  count:'#count-pil', section:'#docket',   cases: SC_CASES.filter(isPil).filter(matches).sort(bySort)},
    {list:'#list-suo',  count:'#count-suo', section:'#suo-motu', cases: SC_CASES.filter(isSuo).filter(matches).sort(bySort)},
    {list:'#list-app',  count:'#count-app', section:'#appeals',  cases: SC_CASES.filter(c=>!isPil(c)&&!isSuo(c)).filter(matches).sort(bySort)},
    {list:'#list-hc',   count:'#count-hc',  section:'#high-courts', cases: HC_CASES.filter(matches).sort(bySort)},
  ];
  for(const g of groups){
    $(g.count).textContent = g.cases.length;
    $(g.list).innerHTML = g.cases.length
      ? g.cases.map(c=>renderCase(c,newSet)).join('')
      : '<div class="gempty">No cases in this section match the current filters.</div>';
  }
  document.querySelectorAll('[data-toggle]').forEach(b=>b.addEventListener('click',()=>{
    const tl=document.getElementById('tl-'+b.dataset.toggle);
    b.setAttribute('aria-expanded', String(tl.classList.toggle('open')));
    b.textContent=b.textContent.includes('▾')?b.textContent.replace('Show','Hide').replace('▾','▴'):b.textContent.replace('Hide','Show').replace('▴','▾');
  }));
  return groups;
}

// Scoped to the docket's own controls — the ledger has separate .fbtn/.tchip
// sets with their own handlers; unscoped selectors double-bind and clicking a
// ledger filter would set fStatus=undefined, emptying every docket section.
document.querySelectorAll('#docket .fbtn').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('#docket .fbtn').forEach(x=>x.classList.remove('active'));
  b.classList.add('active'); fStatus=b.dataset.status; render();
}));
document.querySelectorAll('#theme-chips .tchip').forEach(b=>b.addEventListener('click',()=>{
  const on=b.classList.contains('active');
  document.querySelectorAll('#theme-chips .tchip').forEach(x=>x.classList.remove('active'));
  fTheme=on?null:b.dataset.theme; if(!on)b.classList.add('active'); render();
}));
// precedent feed (newest first)
const NJ_TOPICS = ["Compensation method", "Insurer liability and licence defences", "Claims procedure and jurisdiction", "Criminal sentencing", "Regulation and prevention"];
let njTopic = null;
const njText = j => !fText || (j.title+' '+(j.gist||'')+' '+(j.topic||'')+' '+fmt(j.date)).toLowerCase().includes(fText);
const njMatches = j => (!njTopic || j.topic === njTopic) && njText(j);
(function(){
  const used = [...new Set(DB.notable_judgments.map(j=>j.topic).filter(Boolean))];
  const order = NJ_TOPICS.filter(t=>used.includes(t)).concat(used.filter(t=>!NJ_TOPICS.includes(t)).sort());
  if(!order.length) return;   // untagged data: no chip row at all
  $('#nj-topics').innerHTML = `<button class="tchip active" data-njtopic="">All<span class="tn">${DB.notable_judgments.length}</span></button>`
    + order.map(t=>`<button class="tchip" data-njtopic="${t}">${t}<span class="tn">${DB.notable_judgments.filter(j=>j.topic===t).length}</span></button>`).join('');
  document.querySelectorAll('#nj-topics .tchip').forEach(b=>b.addEventListener('click',()=>{
    njTopic = b.dataset.njtopic || null;
    document.querySelectorAll('#nj-topics .tchip').forEach(x=>x.classList.toggle('active', x===b));
    renderNJ();
  }));
})();
function renderNJ(){
  const rows = DB.notable_judgments.filter(njMatches);
  $('#nj-grid').innerHTML = rows.length ? rows.map(j=>`
  <div class="nj"><div class="njdate">${fmt(j.date)}</div>${j.topic?`<div class="njtopic">${j.topic}</div>`:''}<h4>${j.title}</h4><p>${j.gist}</p>
  <a href="${j.link}" target="_blank" rel="noopener">Read judgment ↗</a></div>`).join('')
    : '<p class="njempty">No judgments match the current topic and search.</p>';
  return rows.length;
}

// One search for the whole page. It narrows the ledger, the three docket
// sections and the precedent feed together, and says how many of each matched.
function setQuery(raw){
  fText = (raw||'').trim().toLowerCase();
  document.querySelectorAll('input[data-q]').forEach(i => { if(i.value.trim().toLowerCase() !== fText) i.value = raw||''; });
  const nd = renderLedger(), groups = render(), nj = renderNJ(); syncPressed();
  $('#gs-clear').hidden = !fText;
  if(!fText){ $('#gs-summary').textContent = ''; return; }
  const nc = groups.reduce((n,g) => n + g.cases.length, 0);
  const firstSection = (groups.find(g => g.cases.length) || {section:'#docket'}).section;
  const part = (n, one, many, href) => n ? `<a href="${href}">${n} ${n===1?one:many}</a>` : `0 ${many}`;
  const total = nd + nc + nj;
  $('#gs-summary').innerHTML = total
    ? `<b>${total}</b> match${total===1?'':'es'} for “${escHtml(raw.trim())}”: `
      + [part(nd,'direction','directions','#ledger'), part(nc,'case','cases',firstSection), part(nj,'judgment','judgments','#precedents')].join(' · ')
    : `No matches for “${escHtml(raw.trim())}”.`;
}
document.querySelectorAll('input[data-q]').forEach(i => i.addEventListener('input', e => setQuery(e.target.value)));
$('#gs-clear').addEventListener('click', () => { setQuery(''); $('#gsearch').focus(); });
renderNJ();

// watchlist
$('#watch-grid').innerHTML = DB.borderline_excluded.map(w=>`
  <div class="wcard"><div class="wc-cases">${w.cases.join('<br>')}</div><div class="wc-why">${w.why}</div></div>`).join('');

render();
syncPressed();
revealHash();
</script>
</body>
</html>
"""


def main() -> None:
    payload = json.dumps(DATA, ensure_ascii=False).replace("</", "<\\/")
    assets = ROOT / "assets"
    html = TEMPLATE
    for ph, fname in [("__MONT__", "mont.b64"), ("__GEIST__", "geist.b64"),
                      ("__LOGOBLUE__", "logo_blue.b64"),
                      ("__FAV32__", "favicon32.b64"), ("__FAV16__", "favicon16.b64")]:
        html = html.replace(ph, (assets / fname).read_text().strip())
        if ph in html:
            raise SystemExit(f"placeholder {ph} still present after injection")
    html = html.replace("__DATA__", payload)
    if "__DATA__" in html:
        raise SystemExit("placeholder __DATA__ still present after injection")
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html)
    # open-data companion: the full dataset, downloadable from the dashboard
    (ROOT / "docs" / "data.json").write_text(json.dumps(DATA, indent=1, ensure_ascii=False))
    print(f"wrote {out} ({len(html)//1024} KB) + docs/data.json")


if __name__ == "__main__":
    main()
