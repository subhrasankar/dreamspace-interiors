from decimal import Decimal

from app.extensions import db
from app.models import Service

SEED_SERVICES = [
    {
        "service_name": "Residential Interior Design",
        "short_description": "Complete end-to-end architectural and aesthetic transformation for apartments, duplexes, and independent homes across West Bengal.",
        "description": (
            "Our flagship Residential Interior Design service brings cohesive warmth, functional ergonomics, "
            "and timeless elegance to your entire home. From spatial zoning and false ceiling lighting layouts "
            "to bespoke furniture, material palettes, and turnkey execution in Kolkata and across West Bengal, "
            "our senior designers craft living environments tailored to your family's lifestyle."
        ),
        "features": "\n".join([
            "2D floor layout & 3D photorealistic architectural renders",
            "Bespoke material, veneer, stone, and upholstery curation",
            "Complete electrical, lighting, and false-ceiling design",
            "Custom millwork, storage optimization, and site supervision",
            "Dedicated project timeline and transparent BOQ costing",
        ]),
        "price": Decimal("250000.00"),
        "consultation_info": "Starting turnkey package • Includes 60-minute initial home & floor-plan consultation",
        "image_url": "/static/images/residential-interior.jpg",
        "is_active": True,
    },
    {
        "service_name": "Modular Kitchen Design",
        "short_description": "Precision-engineered modular kitchens combining BWP marine-grade durability, smart corner ergonomics, and refined finishes.",
        "description": (
            "Designed for Indian culinary workflows and modern aesthetics, our Modular Kitchen Design service "
            "delivers L-shaped, U-shaped, parallel, and island kitchens built with moisture-resistant boards, "
            "soft-close hardware, quartz countertops, and integrated appliance cabinetry."
        ),
        "features": "\n".join([
            "Ergonomic work-triangle planning & appliance zoning",
            "BWP marine-grade plywood with acrylic, PU, or laminate shutters",
            "Tall pantry units, magic corners, and tandem drawer systems",
            "Under-cabinet task lighting and chimney/duct planning",
            "10-year hardware & modular carcass warranty guidance",
        ]),
        "price": Decimal("145000.00"),
        "consultation_info": "Starting modular package • Includes kitchen measurement & 3D layout preview",
        "image_url": "/static/images/modular-kitchen.jpg",
        "is_active": True,
    },
    {
        "service_name": "Bedroom Interior Design",
        "short_description": "Serene, restful master and guest bedrooms with custom wardrobes, ambient lighting, and tactile warm-toned palettes.",
        "description": (
            "We transform bedrooms into restorative private sanctuaries. Our designs balance calm neutral tones, "
            "acoustic comfort, floor-to-ceiling wardrobes, upholstered headboards, and layered warm lighting "
            "so every square foot feels uncluttered and inviting."
        ),
        "features": "\n".join([
            "Floor-to-ceiling sliding or hinged wardrobe interior systems",
            "Custom bed back-panelling with concealed cove lighting",
            "Integrated study nook, dresser vanity, and bedside storage",
            "Curated drapery, blackout layers, and soft textile palette",
            "Climate-conscious finishes suited to humid Bengal summers",
        ]),
        "price": Decimal("95000.00"),
        "consultation_info": "Starting per-bedroom package • Includes wardrobe & lighting concept session",
        "image_url": "/static/images/bedroom-interior.jpg",
        "is_active": True,
    },
    {
        "service_name": "Living Room Interior Design",
        "short_description": "Statement living and dining spaces crafted for warm hospitality, balanced proportions, and curated art and lighting.",
        "description": (
            "Your living room sets the tone for your entire residence. We design conversational seating layouts, "
            "bespoke TV and display consoles, textured accent walls, and layered chandelier-and-sconce lighting "
            "that effortlessly host both quiet evenings and festive gatherings."
        ),
        "features": "\n".join([
            "Custom entertainment unit, fluted wall panelling & niche shelving",
            "Sofa, accent chair, coffee table, and rug proportion planning",
            "Statement ceiling design with dimmable ambient lighting",
            "Foyer partition screens and dining area visual integration",
            "Curated art, brass accents, and indoor planter styling",
        ]),
        "price": Decimal("115000.00"),
        "consultation_info": "Starting living-space package • Includes furniture layout & lighting brief",
        "image_url": "/static/images/living-room.jpg",
        "is_active": True,
    },
    {
        "service_name": "Office Interior Design",
        "short_description": "Productive, brand-aligned corporate offices, studios, and executive suites designed for focus and collaboration.",
        "description": (
            "Our Office Interior Design practice creates contemporary workspaces in Kolkata, Salt Lake Sector V, "
            "and New Town that reflect your brand identity while boosting employee comfort. From acoustic conference "
            "rooms to ergonomic workstations and welcoming reception lounges, every detail is engineered for performance."
        ),
        "features": "\n".join([
            "Reception lounge, executive cabins, and modular workstation grids",
            "Acoustic glass partitions and boardroom AV/lighting integration",
            "Ergonomic seating, cable management, and breakout zones",
            "Fire-safety compliant material selection and HVAC coordination",
            "Phased execution options to minimize business downtime",
        ]),
        "price": Decimal("220000.00"),
        "consultation_info": "Starting commercial package • Includes site audit & capacity zoning plan",
        "image_url": "/static/images/office-interior.jpg",
        "is_active": True,
    },
    {
        "service_name": "Space Planning and Consultation",
        "short_description": "Expert architectural floor-plan optimization, Vastu-aligned zoning, material guidance, and budget roadmaps.",
        "description": (
            "Ideal for homeowners and builders at the pre-construction or handover stage, our Space Planning and "
            "Consultation service resolves circulation bottlenecks, natural daylighting, furniture placement, "
            "and civil modifications before a single brick or cabinet is ordered."
        ),
        "features": "\n".join([
            "Detailed 2D furniture & circulation layout drawings",
            "Electrical, plumbing, and wall-modification guidance drawings",
            "Vastu-harmonious spatial alignment without compromising modernity",
            "Material specification sheet and realistic execution budget estimate",
            "1-on-1 senior architect & interior designer review session",
        ]),
        "price": Decimal("15000.00"),
        "consultation_info": "Fixed consultation & layout package • Up to 1,800 sq. ft. floor plan review",
        "image_url": "/static/images/space-planning.jpg",
        "is_active": True,
    },
    {
        "service_name": "Renovation and Decoration Services",
        "short_description": "Thoughtful structural refreshes, heritage home upgrades, surface makeovers, and final interior styling.",
        "description": (
            "Give older residences or outdated commercial interiors a refined new chapter. Our Renovation and "
            "Decoration service covers flooring replacement, wall panelling, lighting upgrades, bathroom modernisation, "
            "and curated soft-furnishing styling with minimal disruption."
        ),
        "features": "\n".join([
            "Condition assessment, waterproofing, and civil surface renewal",
            "Tile/marble re-cladding, repainting, and textured wall finishes",
            "Lighting fixture upgrades and smart-switch retrofitting",
            "Re-upholstery, custom curtains, mirrors, and decor styling",
            "Single-point contractor coordination and quality inspection",
        ]),
        "price": Decimal("165000.00"),
        "consultation_info": "Starting renovation package • Includes on-site inspection & scope estimate",
        "image_url": "/static/images/renovation-decor.jpg",
        "is_active": True,
    },
]


def seed_services() -> int:
    """Seed the seven core interior design services if not already present.

    Returns the number of newly inserted services.
    """
    inserted = 0
    for item in SEED_SERVICES:
        existing = Service.query.filter_by(service_name=item["service_name"]).first()
        if not existing:
            service = Service(**item)
            db.session.add(service)
            inserted += 1
    if inserted:
        db.session.commit()
    return inserted
