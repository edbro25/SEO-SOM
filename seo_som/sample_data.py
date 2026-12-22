"""Invented sample opportunities. None of these figures describe a real market."""

import re
from dataclasses import dataclass

from .models import ObjectiveType as T


@dataclass(frozen=True)
class Sample:
    name: str
    objective: T
    also: tuple[T, ...]
    problem: str
    customers: str
    segment: str
    business_model: str
    price: float  # per month for subscriptions, per sale otherwise
    geographies: tuple[str, ...]
    searches: int
    growth: float
    competition: float  # the next four are 1-5, higher is better
    willingness_to_pay: float
    profitability: float
    ease: float
    reachable: int
    share: float
    competitors: tuple[str, ...]
    cost: tuple[int, int]
    next_step: str

    @property
    def id(self) -> str:
        return re.sub(r"[^a-z0-9]+", "-", self.name.lower()).strip("-")


NA, UK, EU, AU = "United States", "United Kingdom", "Europe", "Australia"
ALL = (NA, UK, EU, AU)
CON, SMB, ENT = "Consumers", "Small business", "Enterprise"
SUB, ONE, USE = "Subscription", "One-time sale", "Usage-based"

SAMPLES = [
    # AI software and SaaS
    Sample("AI bid writer for trade contractors", T.saas, (T.b2b,), "Contractors lose evenings to writing quotes, and slow quotes lose jobs.", "Electrical, plumbing and HVAC firms with 2 to 20 staff", SMB, SUB, 79, (NA, UK, AU), 27000, .74, 3.8, 4.4, 4.3, 3.7, 180000, .01, ("General proposal tools", "Field service suites"), (15000, 40000), "Interview 10 contractors and quote one real job each by hand."),
    Sample("Meeting follow-up agent for agencies", T.saas, (T.b2b,), "Action items from client calls get lost between tools.", "Marketing and design agencies", SMB, SUB, 39, ALL, 74000, .58, 1.7, 3.4, 4.0, 3.6, 95000, .008, ("AI note takers", "Project management suites"), (20000, 60000), "Test a paid pilot with five agencies."),
    Sample("Review reply assistant for clinics", T.saas, (T.health, T.b2b), "Clinics must answer reviews without revealing patient details.", "Independent dental and medical clinics", SMB, SUB, 59, (NA, UK), 12000, .41, 3.9, 3.8, 4.4, 4.1, 140000, .009, ("Reputation management suites",), (10000, 30000), "Have a healthcare privacy lawyer review 20 sample replies."),
    Sample("Grant finder for nonprofits", T.saas, (T.b2b,), "Small nonprofits miss grants because searching takes too long.", "Nonprofits with under 25 staff", SMB, SUB, 49, (NA, UK), 33000, .36, 3.1, 3.3, 4.1, 3.5, 210000, .007, ("Grant databases", "Freelance grant writers"), (15000, 45000), "Build a weekly matched-grants email for 20 nonprofits."),
    Sample("Churn alerts for small subscription apps", T.saas, (T.emerging,), "Founders find out customers are unhappy when they cancel.", "SaaS companies earning under $1M a year", SMB, USE, 120, ALL, 9000, .47, 3.2, 3.9, 4.2, 3.4, 40000, .012, ("Enterprise customer success tools",), (20000, 50000), "Run the analysis by hand for three founders."),
    Sample("Voice intake agent for law firms", T.saas, (T.b2b, T.emerging), "Missed calls send new clients to the next firm.", "Solo and small law firms", SMB, SUB, 199, (NA,), 18000, .92, 2.6, 4.6, 4.2, 2.9, 160000, .006, ("Answering services", "General voice agents"), (30000, 90000), "Offer after-hours coverage to five firms for a month."),
    # Health and wellness
    Sample("Shift worker sleep kit", T.health, (T.consumer,), "Night workers struggle to sleep in daylight.", "Nurses, drivers and warehouse staff", CON, ONE, 58, ALL, 61000, .52, 4.1, 3.7, 3.6, 4.2, 900000, .006, ("Single-item sleep brands",), (8000, 25000), "Presell 50 kits through a landing page."),
    Sample("Menopause cooling sleepwear", T.health, (T.consumer,), "Night sweats interrupt sleep, and most sleepwear traps heat.", "Women aged 45 to 60", CON, ONE, 85, ALL, 88000, .63, 2.9, 4.2, 3.9, 3.0, 1500000, .003, ("Performance bedding brands", "General sleepwear labels"), (25000, 70000), "Test three fabrics with 15 wearers."),
    Sample("Desk mobility breaks app", T.health, (T.saas, T.consumer), "Desk workers know they should move but ignore reminders.", "Remote office workers", CON, SUB, 8, ALL, 45000, .29, 2.1, 2.3, 3.8, 4.3, 2000000, .003, ("Fitness apps", "Free timer apps"), (5000, 20000), "Measure four-week retention with 100 testers."),
    Sample("Grip strength trainer for over 60s", T.health, (T.consumer, T.household), "Losing grip strength makes everyday tasks harder.", "Adults over 60 and their families", CON, ONE, 45, (NA, UK, EU), 39000, .81, 3.7, 3.5, 3.9, 3.9, 1200000, .004, ("Generic grip trainers",), (12000, 35000), "Ask 10 physical therapists to review a prototype."),
    Sample("Allergy-safe meal plan service", T.health, (T.saas, T.consumer), "Families with several allergies spend hours planning meals.", "Parents of children with food allergies", CON, SUB, 15, (NA, UK, AU), 52000, .34, 3.4, 3.4, 4.0, 3.3, 800000, .005, ("Recipe apps", "Meal kit services"), (12000, 40000), "Run a four-week paid plan for 20 families."),
    Sample("Refillable electrolyte tablets", T.health, (T.consumer, T.household), "Single-use drink sachets create waste and cost more.", "Runners and outdoor workers", CON, SUB, 24, ALL, 135000, .44, 1.5, 3.6, 3.3, 2.7, 2500000, .002, ("Major hydration brands",), (40000, 120000), "Compare subscription interest across two landing pages."),
    # Household products
    Sample("Renter-friendly window insulation", T.household, (T.consumer,), "Renters lose heat but cannot replace windows.", "Renters in cold climates", CON, ONE, 49, (NA, UK, EU), 98000, .57, 3.8, 3.8, 3.7, 3.9, 1800000, .004, ("Plastic film kits", "Heavy curtains"), (15000, 45000), "Test heat loss and removal in 10 apartments."),
    Sample("Under-sink leak sensor", T.household, (T.consumer, T.emerging), "Small leaks go unseen until they cause damage.", "Homeowners and landlords", CON, ONE, 35, ALL, 67000, .33, 2.2, 3.6, 3.2, 2.8, 3000000, .002, ("Smart home brands", "Low-cost alarms"), (35000, 100000), "Survey 50 landlords about past leak costs."),
    Sample("Modular pantry labels and bins", T.household, (T.consumer,), "Fixed-size organizers do not fit real cupboards.", "Families and home organizers", CON, ONE, 42, ALL, 155000, .12, 1.6, 3.1, 3.5, 4.0, 3500000, .002, ("Home storage retailers",), (15000, 50000), "List one made-to-measure set and track orders."),
    Sample("Quiet appliance pads for apartments", T.household, (T.consumer,), "Washer vibration causes neighbor complaints.", "Apartment residents", CON, ONE, 32, ALL, 49000, .38, 3.6, 3.4, 4.1, 4.4, 1600000, .004, ("Generic rubber feet",), (6000, 20000), "Measure noise reduction on five washer models."),
    Sample("Pet hair laundry catcher", T.household, (T.consumer,), "Pet hair survives the wash and clogs filters.", "Households with dogs or cats", CON, ONE, 19, ALL, 121000, .46, 2.4, 3.2, 3.8, 4.3, 4000000, .003, ("Low-cost marketplace sellers",), (7000, 22000), "Compare three designs in 20 homes."),
    Sample("Countertop compost dryer filters", T.household, (T.consumer, T.emerging), "Replacement filters are costly and often out of stock.", "Owners of countertop composters", CON, SUB, 14, (NA, UK, EU), 21000, .69, 4.0, 3.7, 4.2, 4.1, 350000, .015, ("Appliance makers' own filters",), (8000, 24000), "Check patents, then test fit on three machines."),
    # Consumer products
    Sample("Carry-on organizer for medication", T.consumer, (T.health,), "Travelers juggle medicines, papers and cooling needs.", "Travelers who take daily medication", CON, ONE, 54, ALL, 36000, .49, 4.0, 3.9, 4.0, 4.1, 1100000, .005, ("Basic pill cases", "Insulated pouches"), (10000, 30000), "Interview 15 travelers about their last trip."),
    Sample("Kids' repairable headphones", T.consumer, (T.household,), "Children break headphones that cannot be repaired.", "Parents of children aged 5 to 12", CON, ONE, 39, ALL, 83000, .22, 2.5, 3.3, 3.1, 2.6, 2800000, .002, ("Children's audio brands",), (40000, 130000), "Collect failure reasons from 50 parents."),
    Sample("Compact home strength kit", T.consumer, (T.health, T.household), "Home gyms take up too much space.", "City apartment residents", CON, ONE, 129, ALL, 178000, .19, 1.4, 4.0, 3.6, 2.9, 2200000, .002, ("Fitness equipment brands",), (45000, 140000), "Presell a small batch before tooling."),
    Sample("Garden kit for balconies", T.consumer, (T.household,), "Standard planters are too heavy or deep for balconies.", "Urban renters", CON, ONE, 64, ALL, 72000, .42, 3.5, 3.5, 3.6, 3.8, 1700000, .003, ("Garden centers", "Indoor garden brands"), (12000, 38000), "Pilot 25 kits at a spring market."),
    Sample("Adaptive clothing basics", T.consumer, (T.health,), "Standard fastenings are hard to use with limited mobility.", "Adults with limited mobility and carers", CON, ONE, 48, ALL, 57000, .55, 3.7, 3.8, 3.5, 3.1, 1300000, .004, ("Specialist clothing retailers",), (25000, 75000), "Co-design two garments with eight wearers."),
    Sample("Travel-size espresso gear", T.consumer, (T.household,), "Good coffee is hard to make on the road.", "Campers and business travelers", CON, ONE, 95, ALL, 64000, .31, 2.0, 4.1, 3.7, 2.8, 900000, .004, ("Portable coffee brands",), (35000, 110000), "Review 200 complaints about existing products."),
    # Underserved B2B
    Sample("Compliance tracker for food trucks", T.b2b, (T.saas,), "Permits differ by city, and lapses stop trade.", "Food truck owners", SMB, SUB, 35, (NA,), 7000, .39, 4.6, 3.7, 4.3, 3.9, 48000, .03, ("Spreadsheets", "Permit consultants"), (10000, 30000), "Map permit rules for three cities and presell."),
    Sample("Spare parts finder for small factories", T.b2b, (T.saas, T.emerging), "Machines sit idle while staff hunt for old parts.", "Manufacturers with 10 to 100 staff", SMB, USE, 450, (NA, UK, EU), 15000, .28, 4.2, 4.5, 4.0, 2.7, 120000, .006, ("Industrial distributors", "Parts brokers"), (30000, 90000), "Source 20 parts by hand and record time saved."),
    Sample("Shift swap tool for care homes", T.b2b, (T.saas, T.health), "Last-minute gaps force managers to use costly agency staff.", "Care homes and assisted living providers", SMB, SUB, 149, (NA, UK, AU), 11000, .45, 3.7, 4.4, 4.3, 3.4, 65000, .015, ("General scheduling tools", "Staffing agencies"), (20000, 60000), "Shadow two managers through a week of scheduling."),
    Sample("Tenant onboarding for small landlords", T.b2b, (T.saas,), "Move-ins involve scattered forms, keys and deposits.", "Landlords with 5 to 50 units", SMB, SUB, 29, (NA, UK, AU), 24000, .26, 2.8, 3.4, 4.2, 3.8, 400000, .006, ("Property management suites",), (15000, 45000), "Offer a done-for-you move-in to 10 landlords."),
    Sample("Used lab equipment marketplace", T.b2b, (T.emerging,), "Labs struggle to sell equipment and verify its condition.", "University and biotech labs", ENT, USE, 900, (NA, UK, EU), 19000, .35, 3.6, 4.2, 3.6, 2.4, 32000, .02, ("Auction houses", "Equipment dealers"), (50000, 150000), "Broker five sales before building software."),
    Sample("Safety training for solar installers", T.b2b, (T.saas, T.emerging), "Growing crews need training records for every site.", "Solar installation companies", SMB, SUB, 89, (NA, EU, AU), 13000, .61, 4.1, 4.1, 4.2, 3.6, 38000, .025, ("General training libraries",), (18000, 50000), "Build one course with an installer and a safety trainer."),
    # Emerging technology
    Sample("Battery health reports for used EVs", T.emerging, (T.b2b, T.consumer), "Used EV buyers cannot judge battery condition.", "Used car dealers and private buyers", SMB, USE, 49, (NA, UK, EU), 41000, 1.05, 3.8, 4.3, 4.0, 3.0, 220000, .02, ("Manufacturer diagnostics",), (30000, 85000), "Test 25 cars with one dealer partner."),
    Sample("Heat pump performance monitor", T.emerging, (T.household, T.b2b), "Owners cannot tell whether a new heat pump runs efficiently.", "Homeowners and heating installers", CON, SUB, 9, (UK, EU, NA), 34000, .83, 3.9, 3.4, 3.7, 2.9, 900000, .006, ("Manufacturer apps", "Energy monitors"), (30000, 90000), "Monitor 10 homes through one cold month."),
    Sample("On-device transcription for field teams", T.emerging, (T.saas, T.b2b), "Field workers need notes where there is no signal.", "Inspection and survey companies", ENT, SUB, 45, ALL, 16000, .77, 3.3, 4.0, 4.1, 3.3, 150000, .01, ("Cloud transcription tools",), (25000, 70000), "Test accuracy at five noisy sites."),
    Sample("Product carbon data for small brands", T.emerging, (T.b2b, T.saas), "Retailers ask small brands for footprint data they lack.", "Consumer brands with under 50 products", SMB, SUB, 129, (EU, UK, NA), 14000, .66, 3.4, 3.9, 4.0, 3.0, 85000, .01, ("Sustainability consultants", "Enterprise platforms"), (30000, 80000), "Prepare reports for three brands by hand."),
    Sample("Drone roof surveys for insurers", T.emerging, (T.b2b,), "Manual roof inspections are slow and risky.", "Regional insurers and roofing firms", ENT, USE, 180, (NA, UK, AU), 29000, .32, 2.3, 4.3, 3.4, 2.3, 60000, .02, ("Drone survey companies", "Aerial imagery providers"), (50000, 160000), "Complete 20 paid surveys with a licensed operator."),
    Sample("AI search visibility tracker", T.emerging, (T.saas, T.b2b), "Brands cannot see how AI assistants describe them.", "Marketing teams and SEO agencies", SMB, SUB, 99, ALL, 47000, 1.2, 1.9, 4.2, 4.1, 3.5, 250000, .006, ("SEO suites", "New AI visibility startups"), (20000, 60000), "Send weekly reports to 10 agencies and ask them to pay."),
]
