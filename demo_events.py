from dataclasses import dataclass


@dataclass(frozen=True)
class DemoShift:
    role: str
    start_hour: float
    end_hour: float
    capacity: int


@dataclass(frozen=True)
class DemoEvent:
    title: str
    location: str
    photo: str
    day_offset: int
    shifts: tuple[DemoShift, ...]
    description: str
    safety: str
    category: str = 'Festivals & Cultural Events'
    format: str = 'Festival'

    @property
    def poster_url(self):
        return f'/static/demo-events/{self.photo}.webp'


RECRUITING_EVENTS = (
    DemoEvent(
        'Riverside Arts Festival', 'Eastville Park, Bristol', 'riverside-arts', 7,
        (DemoShift('Workshop welcome steward', 10, 13, 2), DemoShift('Materials and access steward', 13, 16, 1)),
        'Local artists lead outdoor sketching and watercolour sessions beside the lake. Volunteers welcome drop-in visitors, replenish materials and direct people to the accessible worktables.',
        'Sign in at the information tent by the lake path. Keep the shared path and the bank clear, secure easels if the wind picks up and pause outdoor sessions if the duty lead closes the site.',
    ),
    DemoEvent(
        'City Charity Run', 'Millennium Square, Bristol Harbourside', 'city-charity-run', 8,
        (DemoShift('Route marshal', 8, 11.5, 6), DemoShift('Finish-line water steward', 9, 12, 4)),
        'A timed 5 km run around the Floating Harbour raises funds for a community food pantry. Route marshals guide runners at junctions and the finish team hands out water and directs runners to recovery space.',
        'Collect a high-visibility vest and radio at the start desk. Keep pedestrians and cyclists moving on shared paths. Call the route supervisor for incidents and leave road crossings to authorised traffic marshals.',
        category='Sporting & Competitive Events', format='Competition',
    ),
    DemoEvent(
        'Community Skills Workshop', 'Bristol Central Library, College Green', 'community-skills', 10,
        (DemoShift('Registration and materials assistant', 9.5, 12.5, 3), DemoShift('Repair table assistant', 13, 16, 4)),
        'A free repair workshop teaches basic mending and how to care for bicycles and household items. Volunteers check in booked participants, sort donated materials and reset workbenches between sessions.',
        'Check in at the library reception. Keep bags out of access aisles and return sharp tools to the session lead. Only designated repairers may handle mains-powered equipment.',
        category='Educational & Training Seminars', format='Training Class',
    ),
)

COMPLETED_EVENT = DemoEvent(
    'Harbourside Street Arts Festival', 'Lloyds Amphitheatre, Bristol Harbourside', 'harbourside-street-arts', -1,
    (DemoShift('Audience access steward', 12, 15, 4), DemoShift('Site pack-down assistant', 17, 19, 3)),
    'Street theatre, acoustic sets and circus workshops share an open-air site. Stewards guide audiences between performances, keep access routes open and help the site team clear signage at closing.',
    'Meet at the volunteer desk by the amphitheatre entrance. Keep the quayside access lane clear and refer crowding or lost-child reports to the event control team.',
)

VERIFIED_EVENTS = (
    DemoEvent(
        'Blaise Makers Fair', 'Blaise Castle Estate, Bristol', 'blaise-makers-fair', -18,
        (DemoShift('Makers tent steward', 10, 13, 4),),
        'Independent makers demonstrate weaving, woodturning and ceramics at stalls on the estate lawns. Stewards help visitors find demonstrations and keep the busiest stalls accessible.',
        'Check tent ropes and cable covers at the start of the shift. Keep the emergency vehicle lane free and direct visitors to the paved route when the grass is wet.',
    ),
    DemoEvent(
        'Floating Harbour Light Trail', 'Castle Bridge, Bristol', 'floating-harbour-light-trail', -37,
        (DemoShift('Light trail route steward', 17, 21, 6),),
        'Temporary light installations turn the harbour crossing into a self-guided evening route. Volunteers explain the trail, direct visitors towards step-free crossings and relay updates to event control.',
        'Carry the issued torch and radio. Keep the bridge entrance free of queues and report unlit sections or loose cable covers before admitting visitors.',
    ),
    DemoEvent(
        'Bedminster Mural Walk', 'North Street, Bedminster, Bristol', 'bedminster-mural-walk', -59,
        (DemoShift('Walking tour check-in steward', 11, 14, 3),),
        'Guided walks introduce the large-scale murals along North Street and the stories behind them. The check-in team hands out route maps and staggers departures to keep groups small.',
        'Hold groups at agreed stops off the carriageway. Keep shop entrances open and use marked crossings when moving between mural sites.',
    ),
    DemoEvent(
        'Old City Carnival', 'College Green, Bristol', 'old-city-carnival', -77,
        (DemoShift('Parade assembly steward', 11.5, 15, 8),),
        'Dance groups and brass bands assemble for a neighbourhood parade through the city centre. Stewards check in performers, direct them to their marked positions and keep the pedestrian corridor open.',
        'Take instructions from the parade lead. Keep clear of moving floats, maintain barrier gaps for emergency access and send separated families to the information point.',
    ),
    DemoEvent(
        'Floating Harbour Heritage Day', 'Underfall Yard, Bristol', 'harbour-heritage-day', -95,
        (DemoShift('Quayside visitor steward', 10, 13.5, 5),),
        "Restored working boats and displays about Bristol's docks fill a day of maritime history. Quayside stewards help visitors find viewing points and manage the queue for guided yard tours.",
        'Stay behind the marked quayside boundary. Leave all boarding decisions to vessel crews and radio event control if anyone falls into the water.',
    ),
    DemoEvent(
        'Windmill Hill Harvest Fair', 'Windmill Hill City Farm, Bristol', 'windmill-hill-harvest-fair', -118,
        (DemoShift('Garden demonstration steward', 10, 13, 4),),
        'Growers share seed-saving techniques, seasonal produce and ideas for small garden beds. Volunteers guide groups around the demonstration plots and point families to handwashing stations.',
        'Keep visitors on the designated paths. Store tools between demonstrations and offer handwashing before people enter the food area.',
    ),
    DemoEvent(
        'Harbourside Street Food Festival', 'Lloyds Amphitheatre, Bristol Harbourside', 'harbourside-street-food', -142,
        (DemoShift('Food court queue steward', 11, 14.5, 6),),
        'Local kitchens serve street food and run short cooking demonstrations. Volunteers manage queue space, direct visitors to shared seating and help people find vendor allergen information.',
        'Leave cooking and allergen advice to the vendors. Keep the service corridor open and report spills promptly so the site team can make the surface safe.',
    ),
    DemoEvent(
        'Ashton Court Balloon Evening', 'Ashton Court Estate, Bristol', 'ashton-court-balloon-evening', -169,
        (DemoShift('Viewing field steward', 17.5, 21.5, 8),),
        'Balloon crews give tethered demonstrations and light their balloons after dusk when conditions allow. The viewing team guides families to the marked viewing field and helps visitors find the exits after the display.',
        "Keep the public behind the field boundary and leave balloon handling to the flight teams. Follow the duty lead's instructions if wind conditions pause the display.",
    ),
    DemoEvent(
        'Ashton Court Folk Weekend', 'Ashton Court Estate, Bristol', 'ashton-court-folk-weekend', -194,
        (DemoShift('Meadow stage steward', 12, 16, 5),),
        'Regional folk bands and community choirs perform on an open-air stage. Meadow stewards show visitors to the accessible viewing area and keep the route between the stage and information tent clear.',
        'Keep seating and picnic blankets out of the marked corridor. Refer equipment issues to the stage manager and direct anyone needing help to the first-aid tent.',
    ),
)

DEMO_EVENTS = RECRUITING_EVENTS + (COMPLETED_EVENT,) + VERIFIED_EVENTS
