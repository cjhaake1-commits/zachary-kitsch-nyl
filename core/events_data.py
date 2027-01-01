import json
from pathlib import Path

RESEARCH_UPDATED = "2027-01-01"
DRC = "Daytona Regional Chamber of Commerce"
DRC_URL = "https://members.daytonachamber.com/events?oe=true"
OBC = "Ormond Beach Chamber of Commerce"
OBC_URL = "https://business.ormondchamber.com/events/calendar"
POSD = "Port Orange South Daytona Chamber of Commerce"
POSD_URL = "https://business.pschamber.com/events/calendar"
WVC = "West Volusia (DeLand) Regional Chamber of Commerce"
WVC_URL = "https://www.delandchamber.org/events"
SEV = "Southeast Volusia Chamber of Commerce"
SEV_URL = "https://business.sevchamber.com/member-events"
PCF = "Palm Coast-Flagler Regional Chamber of Commerce"
PCF_URL = "https://business.pcfchamber.com/chamber-calendar"
HTN = "Hometown News Volusia business briefs, week of Jan. 1, 2027"
HTN_URL = "https://www.hometownnewsvolusia.com/business/business_briefs/week-of-jan-1-2027/article_d9440fba-23f7-5a16-8e69-5887005bdf08.html"

VERIFIED = "Organizer-listed; checked on the organizer's public page"
PARTIAL = "Organizer calendar lists the date; confirm time, venue and access"
NEWS = "Listed in local business news; confirm with organizer"

def ev(date, time, event, city, location, url=DRC_URL, org=DRC, access="Confirm with organizer",
       objective="Introductions", importance=90, verification=VERIFIED,
       fit="Local business owners, professionals and referral partners"):
    return dict(date=date,time=time,event=event,city=city,location=location,url=url,organization=org,
                access=access,objective=objective,importance=importance,
                fit=fit,verification=verification,source_checked=RESEARCH_UPDATED)

NEW_EVENTS = [
 # Daytona Regional Chamber
 ev("2027-01-07","4:00 PM - 5:00 PM","Joint Ribbon Cutting - Residence Inn by Marriott Oceanfront Ormond Beach","Ormond Beach","Residence Inn - Oceanfront Ormond Beach, 251 S. Atlantic Ave., Ormond Beach",HTN_URL,DRC+" & "+OBC,access="Confirm with organizer",verification=NEWS),
 ev("2027-01-12","See organizer","Eggs & Issues: Powering Florida's Future - Panel Discussion on Data Centers","Daytona Beach","Location TBD, Daytona Beach area","https://members.daytonachamber.com/events/Eggs%20Issues%20Powering%20Floridas%20Future%20%20The%20Role%20of%20Data%20Centers%20in%20a%20Stronger%20More%20Competitive%20Florida%20%20LOCATION%20TBD-10620/details",DRC,verification=PARTIAL,importance=92),
 ev("2027-01-29","See organizer","Brew & Build: Great Coffee, Meaningful Connections (first of 2027)","Daytona Beach","Location to be announced, Daytona Beach area","https://members.daytonachamber.com/events/Brew%20Build%20Great%20Coffee%20Meaningful%20Connections%20Friday%20January%2029%202027%20%20Location%20to%20be%20announced-10616/details",DRC,verification=PARTIAL,importance=94),
 ev("2027-02-04","See organizer","107th Annual Meeting presented by Halifax Health","Daytona Beach","Daytona Beach area; confirm venue","https://members.daytonachamber.com/events/107thAnnual%20Meeting%20presented%20by%20Halifax%20Health-10607/details",DRC,verification=PARTIAL,importance=92),
 # Ormond Beach Chamber
 ev("2027-01-06","See organizer","Community Happy Hour","Ormond Beach","Ormond Beach; confirm venue",OBC_URL,OBC,verification=PARTIAL),
 ev("2027-01-08","See organizer","Morning Member Meetup - Pirate's Cove","Ormond Beach","Pirate's Cove, Ormond Beach area",OBC_URL,OBC,verification=PARTIAL,importance=92),
 ev("2027-01-13","See organizer","Business After Hours with Camp Boggy Creek","Ormond Beach","Camp Boggy Creek area; confirm venue",OBC_URL,OBC,verification=PARTIAL,importance=95,fit="Chamber members, nonprofit leaders and community partners"),
 ev("2027-01-14","See organizer","Joint Chamber Ribbon Cutting - D.R. Horton","Ormond Beach","Ormond Beach; confirm venue",OBC_URL,OBC,verification=PARTIAL,importance=80),
 ev("2027-01-20","See organizer","Economic Prosperity Hour","Ormond Beach","Ormond Beach; confirm venue",OBC_URL,OBC,verification=PARTIAL),
 ev("2027-01-28","6:00 PM - 9:30 PM","82nd Annual Installation Banquet","Daytona Beach","Hard Rock Hotel, 918 N. Atlantic Ave., Daytona Beach",HTN_URL,OBC,access="Registration required; call 386-677-3454 for ticket pricing",verification=NEWS,importance=93),
 # Port Orange South Daytona Chamber
 ev("2027-01-08","8:00 AM - 9:00 AM","Morning Mix & Mingle","Port Orange","The Gallery, Port Orange (news listing: 6241 S. Williamson Blvd., Port Orange)",POSD_URL,POSD,access="$5 members; $10 non-members",importance=93),
 ev("2027-01-13","See organizer","2027 Lunch & Learn - How AI Can Make Your Business Grow","Port Orange","Port Orange area; confirm venue",POSD_URL,POSD,verification=PARTIAL,importance=85),
 ev("2027-01-16","See organizer","2027 Better Life Health & Business Expo","Daytona Beach Shores","Daytona Beach Shores Community Center (per third-party listing); confirm",POSD_URL,POSD,verification=PARTIAL,importance=90),
 ev("2027-01-21","See organizer","Business After Hours - Wadsworth Flooring & Remodeling","Port Orange","Wadsworth Flooring & Remodeling; confirm address",POSD_URL,POSD,verification=PARTIAL,importance=92),
 ev("2027-01-28","See organizer","Coffee and Connections","Port Orange","Port Orange area; confirm venue",POSD_URL,POSD,verification=PARTIAL,importance=92),
 # West Volusia / DeLand
 ev("2027-01-07","12:00 PM - 1:00 PM","Network At Noon","DeLand","Sparrow's Grille, DeLand",WVC_URL,WVC,importance=93),
 ev("2027-01-21","5:00 PM - 6:30 PM","Volusia Vibe: Business After Hours at Persimmon Hollow Brewing Co.","DeLand","Persimmon Hollow Brewing Co., DeLand",WVC_URL,WVC,importance=94),
 ev("2027-01-25","5:30 PM - 7:30 PM","137th Annual Meeting & Installation","DeLand","Athens Theatre, DeLand",WVC_URL,WVC,importance=90),
 # Southeast Volusia / New Smyrna Beach
 ev("2027-02-03","11:30 AM - 1:00 PM","2027 State of Series - State of the Cities","New Smyrna Beach","New Smyrna Beach area; confirm venue",SEV_URL,SEV,importance=88,fit="Community leaders and stakeholders from New Smyrna Beach, Edgewater and Oak Hill"),
 ev("2027-04-03","7:30 AM - 12:00 PM","2027 Amazing Race: Chamber Series","New Smyrna Beach","New Smyrna Beach",SEV_URL,SEV,importance=80),
 # Palm Coast / Flagler
 ev("2027-01-08","4:00 PM - 6:00 PM","3rd Anniversary Celebration & Ribbon Cutting - HavenNexus Advanced Psychiatry and TMS","Palm Coast","HavenNexus, Palm Coast; confirm address",PCF_URL,PCF,importance=80),
 ev("2027-01-28","6:00 PM - 8:30 PM","2027 Annual Meeting & Awards","Palm Coast","Palm Coast area; confirm venue",PCF_URL,PCF,importance=90),
 ev("2027-03-06","10:00 AM - 3:00 PM","SpringFest 2027","Palm Coast","Town Center, Palm Coast",PCF_URL,PCF,importance=78),
 # Professional / young professional
 ev("2027-01-14","5:30 PM - 9:00 PM","DisruptHR Daytona 4.0 (professional networking)","Daytona Beach","Jackie Robinson Ballpark, 105 East Orange Avenue, Daytona Beach","https://www.eventbrite.com/e/disrupt-daytona-40-tickets-2003898678892","DisruptHR Daytona (Eventbrite)",access="Ticketed; see Eventbrite",importance=90,fit="HR professionals, business leaders and entrepreneurs"),
 ev("2027-01-05","7:30 AM - 9:00 AM","Hispanic Chamber of Central Florida - AM Connections","Deltona","The Center at Deltona, 1640 Dr. Martin Luther King Blvd., Deltona",HTN_URL,"Hispanic Chamber of Commerce of Central Florida",verification=NEWS,importance=85),
 ev("2027-01-06","Doors 7:45 AM","1 Million Cups West Volusia - First Anniversary","DeBary","O'Leary's Irish Pub, 24 N. Charles Richard Beall Blvd., DeBary",HTN_URL,"1 Million Cups West Volusia",access="Free entrepreneur gathering",verification=NEWS,importance=85,fit="Entrepreneurs and small-business owners"),
]

RECURRING = [
 dict(Event="Victory Lane BNI (hybrid)",Area="Daytona Beach",Pattern="Thursdays, 7:30 AM; GameTime, 250 Daytona Blvd, Daytona Beach",Source="https://bniamerica.com/en-US/chapterdetail?chapterId=QbDPZGr9tLurGGDOH9ty5A%3D%3D&name=Victory%20Lane%20BNI"),
 dict(Event="1 Million Cups East Volusia",Area="Daytona Beach",Pattern="Wednesdays, 9:00 AM; Cinematique, 242 S. Beach St., Daytona Beach",Source=HTN_URL),
 dict(Event="1 Million Cups West Volusia",Area="DeBary",Pattern="Wednesdays, 8:30 AM; O'Leary's Irish Pub, DeBary",Source=HTN_URL),
 dict(Event="Office Octane",Area="DeLand",Pattern="Mondays, 8:00 AM; Wayne G. Sanborn Activity Center, 815 S. Alabama Ave., DeLand",Source="https://www.delandchamber.org/events"),
 dict(Event="Port Orange South Daytona Leads Group II",Area="Port Orange",Pattern="Tuesdays; confirm time and venue",Source=POSD_URL),
 dict(Event="Ormond Beach Chamber Networking Group 2",Area="Ormond Beach",Pattern="Listed Jan 13 and Jan 27, 2027; confirm time and venue",Source=OBC_URL),
 dict(Event="Southeast Volusia Habitat Build Day",Area="New Smyrna Beach",Pattern="Usually last Friday of the month, 8:00 AM - 12:00 PM; volunteer nonprofit activity",Source=SEV_URL),
]
for r in RECURRING:
    r["Verification"]="Recurring — confirm individual date"
    r["Checked"]=RESEARCH_UPDATED

ORIGINAL=json.loads((Path(__file__).resolve().parents[1]/"data"/"original_events.json").read_text())
CALENDARS = {
 "Daytona Regional Chamber":DRC_URL,
 "Ormond Beach Chamber":OBC_URL,
 "Port Orange South Daytona Chamber":POSD_URL,
 "West Volusia (DeLand) Chamber":WVC_URL,
 "Southeast Volusia Chamber":SEV_URL,
 "Palm Coast-Flagler Chamber":PCF_URL,
 "Hometown News Volusia business briefs":HTN_URL,
}
