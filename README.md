# Zachary Kitsch Command Center

A mobile-responsive Streamlit command center for Zachary Kitsch, New York Life, serving Daytona Beach, Volusia County and nearby Flagler County. It is based on the command center built for Melissa Millan and keeps the same workflows, lead qualification rules and export formats.

## Target markets

1. **501(c)(3) nonprofits**: executive directors, CFOs and boards. Topics include key-person coverage, retention plans for key staff (457(b)/457(f)), endowment and reserve strategies, donor planned giving, and charitable gift annuity partners.
2. **Networking**: Daytona Regional Chamber, Ormond Beach, Port Orange South Daytona, West Volusia (DeLand), Southeast Volusia and Palm Coast-Flagler chambers, BNI, and entrepreneur and professional meetups.
3. **401(k) rollovers**: job changers, retirees and separations, with notes on large local employers and 403(b)/457(b) plans.

## Features

- **Target market pages**: 501(c)(3) Nonprofits (verified starter contacts, a research list of 107 local nonprofits from IRS filings, and gift annuity partners), Networking Hub, 401(k) Rollover Center, and Email Scripts for each market.
- **Customize My App**: top bar, sidebar, or `?customize=1`. Change name, title, branding, theme, home city, radius, niches, licensed states (default FL), signature phone and email, outreach tone, visible modules and bookmarks. Copy a customized link or export/import a JSON preset.
- **Lead Generation**: natural-language public web search, the same qualification gates used for Christopher Haake's lists, review tools, and separate verified-email Salesforce, phone-only and dossier exports, plus a personalized scripts PDF.
- **Event Prospecting and Event Schedule**: Daytona-area events checked against organizer pages, with unverified listings marked.
- Daily activity planning, pipeline, relationship tracking, outreach drafts, marketing, meeting preparation and coaching.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Run tests with `python -m pytest -q tests`.

## Deploy

In Streamlit Community Cloud, create an app from this repository, select the `main` branch, and set the main file path to `app.py`. No API keys or database are required.

## Data and privacy

The starter contacts are business contact details published by the organizations themselves on their public websites. The repository contains no client records or credentials. Each visitor's leads and activity remain in that browser session. Download a workspace backup from **Customize My App** to retain work after closing the session. Customization links contain preferences only.

Public search engines may limit automated requests. The app then provides external search links. Unverified candidates remain on hold until reviewed. Publicly listed contact information is not a guarantee of deliverability or permission to contact someone.

The default Salesforce download preserves the 18-column NYL Consumers Import Template, including trailing spaces in its headers. An optional export adds Country/Territory. All qualified records are checked against the user's licensed states.

Event listings are research only. The app never registers for events, contacts organizers, or sends outreach.
