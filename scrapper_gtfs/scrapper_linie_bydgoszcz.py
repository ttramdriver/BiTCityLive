import csv
import json
import os
from collections import Counter

def mapuj_nazwe_kranca(nazwa_przystanku, route_type):
    nazwa_norm = nazwa_przystanku.strip()
    if nazwa_norm == "Toruńska/Zajezdnia Tramwajowa":
        return "Zajezdnia Tramwajowa"
    if route_type == '0' and nazwa_norm == "Toruńska/Kazimierza Wielkiego":
        return "Zajezdnia Tramwajowa"
    return nazwa_norm.split('/')[0].strip()

def generuj_trasy_gtfs():
    script_dir = os.path.dirname(os.path.abspath(__file__))

    routes_file = os.path.join(script_dir, 'routes.txt')
    trips_file = os.path.join(script_dir, 'trips.txt')
    stop_times_file = os.path.join(script_dir, 'stop_times.txt')
    stops_file = os.path.join(script_dir, 'stops.txt')

    print("Ładowanie plików GTFS")
    routes = {}
    with open(routes_file, 'r', encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            routes[row['route_id'].strip()] = {
                'nazwa': row['route_short_name'].strip(),
                'typ': row.get('route_type', '').strip()
            }

    # 2. Przystanki
    stops = {}
    with open(stops_file, 'r', encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            stop_id = row['stop_id'].strip()
            kod = row.get('stop_code', '').strip() or stop_id
            stops[stop_id] = {
                'kod': f"B{kod}",
                'nazwa': row.get('stop_name', '').strip().replace(' - ', '/')
            }
    trip_stops = {}
    with open(stop_times_file, 'r', encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            trip_id = row['trip_id'].strip()
            stop_id = row['stop_id'].strip()
            if trip_id not in trip_stops:
                trip_stops[trip_id] = []
            trip_stops[trip_id].append((int(row['stop_sequence']), stop_id))
    route_trips = {}
    with open(trips_file, 'r', encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            route_id = row['route_id'].strip()
            trip_id = row['trip_id'].strip()
            if route_id not in route_trips:
                route_trips[route_id] = []
            route_trips[route_id].append(trip_id)
    wynik = {}
    liczba_wariantow = 0

    for route_id, route_info in routes.items():
        nazwa_linii = route_info['nazwa']
        route_type = route_info['typ']
        trips_for_route = route_trips.get(route_id, [])
        if not trips_for_route: continue
        pattern_counts = Counter()
        for trip_id in trips_for_route:
            if trip_id not in trip_stops: continue
            posortowane = sorted(trip_stops[trip_id], key=lambda x: x[0])
            if len(posortowane) < 2: continue

            pattern = tuple(stop_id for seq, stop_id in posortowane)
            pattern_counts[pattern] += 1

        if not pattern_counts: continue
        # Zachowaj wszystkie unikalne warianty tras, posortowane od najczęstszych
        wszystkie_wzorce = pattern_counts.most_common()

        if nazwa_linii not in wynik:
            wynik[nazwa_linii] = {}

        for pattern, count in wszystkie_wzorce:
            lista_koncowa = []
            for stop_id in pattern:
                if stop_id in stops:
                    lista_koncowa.append({
                        'kod': stops[stop_id]['kod'],
                        'nazwa': stops[stop_id]['nazwa']
                    })

            if lista_koncowa:
                pierwszy_przystanek = lista_koncowa[0]['nazwa']
                while len(lista_koncowa) >= 2:
                    baza1 = lista_koncowa[0]['nazwa'].split('/')[0].strip().lower()
                    baza2 = lista_koncowa[1]['nazwa'].split('/')[0].strip().lower()
                    if baza1.startswith(baza2) or baza2.startswith(baza1):
                        lista_koncowa.pop(0)
                    else:
                        break

                cel = mapuj_nazwe_kranca(lista_koncowa[-1]['nazwa'], route_type)
                start = mapuj_nazwe_kranca(pierwszy_przystanek, route_type)

                prawdziwy_kierunek = cel
                if prawdziwy_kierunek in wynik[nazwa_linii]:
                    prawdziwy_kierunek = f"{cel} (z: {start})"
                nr_wariantu = 2
                while prawdziwy_kierunek in wynik[nazwa_linii]:
                    prawdziwy_kierunek = f"{cel} (z: {start}, wariant {nr_wariantu})"
                    nr_wariantu += 1

                wynik[nazwa_linii][prawdziwy_kierunek] = lista_koncowa
                liczba_wariantow += 1

    plik_wyjsciowy = os.path.join(script_dir, 'trasy_bydgoszcz.json')
    with open(plik_wyjsciowy, 'w', encoding='utf-8') as f:
        json.dump(wynik, f, ensure_ascii=False, indent=4)

    print(f"Wygenerowano plik z trasami: {plik_wyjsciowy} ({len(wynik)} linii, {liczba_wariantow} wariantów tras)")

if __name__ == "__main__":
    generuj_trasy_gtfs()