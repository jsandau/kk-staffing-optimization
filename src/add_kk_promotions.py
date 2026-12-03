import csv
from datetime import date
from collections import defaultdict
from pathlib import Path
import argparse

parser=argparse.ArgumentParser(description='Add promotion features from user-supplied Instagram evidence.')
parser.add_argument('--input',default='daily_staffing_enriched.csv')
parser.add_argument('--output',default='daily_staffing_with_promotions.csv')
parser.add_argument('--calendar',default='kk_promotion_calendar.csv')
args=parser.parse_args()
with open(args.input,encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f); rows=list(reader); original_fields=reader.fieldnames
flags=['fac','senior_thursday','breakfast_klub','hockey_pregame','live_music','giveaway','watch_party','special_event','graduation_special','power_hour','patio_event_advertised']
calendar=[]
def add(day,name,types,source,certainty='dated_advertisement',time='',notes=''):
    calendar.append(dict(date=day,promotion=name,features=';'.join(types),evidence=certainty,source=source,time=time,notes=notes))
# Explicit dates, including events announced for a later date than the post.
add('2025-11-22','Minnesota vs Northwestern watch party',['watch_party','special_event'],'2025-11-19 Instagram caption',time='11 AM through game',notes='Away-game watch party; $15 rail mixers and taps during game.')
add('2025-12-11','Last Senior Thursday of semester',['senior_thursday'],'2025-12-11 Instagram caption',time='Evening')
add('2026-01-22','Senior Thursday return and VIP KARD giveaways',['senior_thursday','giveaway','special_event'],'2026-01-21 Instagram caption',time='10 PM, 11 PM, midnight giveaways')
add('2026-01-30','Breakfast Klub sweatshirt pickup',[],'2026-01-28 Instagram caption',time='2–6 PM',notes='Pickup only; not counted as a new giveaway or breakfast event.')
add('2026-03-19','Wild vs Blackhawks watch party and signed jersey giveaway',['watch_party','giveaway','special_event'],'2026-03-18 Instagram caption',time='6:30 PM')
add('2026-03-28','Après Ski Party',['live_music','special_event','patio_event_advertised'],'2026-03-23 and 2026-03-27 Instagram captions',notes='Outdoor DJ and patio advertised; actual opening not verified.')
add('2026-04-09','Glenny Balls / Chica Chida tour',['special_event'],'2026-04-01 Instagram caption',time='8 PM meet & greet; 9 PM party')
add('2026-04-11','Wild vs Predators watch party and signed jersey raffle',['watch_party','giveaway','special_event'],'2026-04-08 Instagram caption',time='4 PM')
add('2026-04-30','Senior Thursday discounted senior send-off ticket offer',['senior_thursday','special_event'],'2026-04-28 Instagram caption',time='Evening')
add('2026-05-07','Last Senior Thursday of spring semester',['senior_thursday'],'2026-05-06 Instagram caption',time='Evening')
add('2026-05-09','Senior send-off party',['special_event'],'2026-04-28 Instagram caption',time='3–5 PM open bar and food; party starts 3 PM')
for day in range(15,19):
    add(f'2026-05-{day}','Graduation weekend specials',['graduation_special','special_event'],'2026-05-10 Instagram caption',time='9 AM–noon')
add('2026-06-19','Patio DJ',['live_music','patio_event_advertised'],'2026-06-18 Instagram caption')
add('2026-06-20','Patio live band',['live_music','patio_event_advertised'],'2026-06-18 Instagram caption')
add('2026-09-05','Breakfast Klub',['breakfast_klub'],'2026-09-04 Instagram caption',time='9 AM–noon',notes='Explicitly advertised even though existing football schedule flag is 0.')
add('2026-09-10','First Senior Thursday of fall semester',['senior_thursday'],'2026-08-31 Instagram caption',time='Evening')
add('2026-09-12','Breakfast Klub and Power Hour',['breakfast_klub','power_hour'],'2026-09-11 Instagram caption',time='9 AM–noon; Power Hour starts 2 PM')
for day in ['2026-09-18','2026-09-25','2026-10-02','2026-10-10']:
    add(day,'Live Music on the Patio',['live_music','patio_event_advertised'],'2026-09-16 Instagram caption','weather_conditional_advertisement','8–10 PM','Weather permitting; not proof of performance or opening.')
add('2026-09-19','Breakfast Klub and Power Hour',['breakfast_klub','power_hour'],'2026-09-18 Instagram caption',time='8–10:30 AM; 10:30–11:30 AM')
add('2026-09-19','Miller Lite Patio Party',['special_event','live_music','giveaway','patio_event_advertised'],'2026-09-18 Instagram caption',time='7–10 PM',notes='Bags competition, raffle, specials and DJ.')
# Preserve out-of-range event for future data extensions, not joined to current data.
add('2026-11-21','Last home game day: Breakfast Klub, Power Hour, DJ and senior offer',['breakfast_klub','power_hour','live_music','special_event'],'2026-11-16 Instagram caption',time='8–10:30 AM; 10:30–11:30 AM; DJ 1–5 PM',notes='Outside current dataset.')
# Recurrence rules; do not use realized labor or attendance to determine features.
for r in rows:
    d=r['date']; w=r['weekday']; academic=r['academic_period']; on_break=r['spring_break']=='1' or r['thanksgiving_break']=='1' or academic in ('winter_break','summer_period')
    if w=='Friday' and academic in ('fall_semester','spring_semester') and not on_break:
        add(d,'Friday After Class',['fac'],'User description and September 2026 Deals story','inferred_recurrence','2–8 PM','Assume school-year Fridays except flagged breaks; finals included.')
    if w=='Thursday' and not on_break:
        if '2025-11-01'<=d<='2025-12-11':
            source='2025-12-11 Instagram caption and 2026-01-21 reference to previous semester'; ev='inferred_recurrence'
        elif '2026-01-22'<=d<='2026-05-07':
            source='2026-01-21 and 2026-05-06 Instagram captions'; ev='announced_recurrence'
        elif '2026-09-10'<=d<='2026-10-31':
            source='2026-08-31 Instagram caption'; ev='announced_recurrence'
        else: source=None
        if source and not any(e['date']==d and 'senior_thursday' in e['features'].split(';') for e in calendar):
            add(d,'Senior Thursday',['senior_thursday'],source,ev,'Evening','Breaks excluded by assumption.')
    if d>='2026-09-05' and w=='Saturday' and r['home_football_game']=='1' and not any(e['date']==d and 'breakfast_klub' in e['features'].split(';') for e in calendar):
        add(d,'Breakfast Klub',['breakfast_klub'],'2026-09-04 Instagram caption and existing home football schedule','announced_recurrence','Morning','Saturday home games only; no extrapolation to 2025.')
    if d>='2026-10-13' and r['home_hockey_game']=='1':
        add(d,'Men’s hockey pregame season pass',['hockey_pregame'],'2026-10-13 Instagram caption and existing home hockey schedule','announced_recurrence','Normal business hours until puck drop')
bydate=defaultdict(list)
for e in calendar: bydate[e['date']].append(e)
new_fields=flags+['promotion_evidence','promotion_evidence_count','patio_extended_season_proxy','patio_extended_open_proxy']
for r in rows:
    d=r['date']; events=bydate[d]; fs={f for e in events for f in e['features'].split(';') if f}
    for f in flags: r[f]=int(f in fs)
    r['bar_promotions']='; '.join(dict.fromkeys(e['promotion'] for e in events))
    r['promotion_evidence']='; '.join(sorted({e['evidence'] for e in events})) if events else 'unknown'
    r['promotion_evidence_count']=len(events)
    # 1 = explicitly dated advertising for a promotional event; blank otherwise, never verified no-promotion.
    r['promotion_confirmed']=1 if any(e['evidence']=='dated_advertisement' and e['features'] for e in events) else ''
    r['patio_extended_season_proxy']=int('2026-03-28'<=d<='2026-10-31')
    r['patio_extended_open_proxy']=int(r['patio_extended_season_proxy']==1 and r['patio_weather_eligible']=='1')
with open(args.output,'w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=original_fields+new_fields);writer.writeheader();writer.writerows(rows)
with open(args.calendar,'w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=['date','promotion','features','evidence','source','time','notes']);writer.writeheader();writer.writerows(sorted(calendar,key=lambda e:(e['date'],e['promotion'])))
print('Rows:',len(rows),'Columns:',len(original_fields+new_fields),'Calendar entries:',len(calendar))
print({f:sum(r[f] for r in rows) for f in new_fields if f not in ['promotion_evidence']})
print('Dates with promotion evidence:',sum(bool(bydate[r['date']]) for r in rows))
assert len(rows)==365 and len({r['date'] for r in rows})==365
