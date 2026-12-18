# Kubernetes megajánlott jegyes feladat – BA64FC

Namespace: ba64fc

Python Service port: 32126

Nginx NodePort: 31602

## 1. Az alkalmazás áttekintése

Az alkalmazás egy Nginx frontendből és egy Flask backendből áll, ezen kívül van egy load generator, ami a backendet terheli.

- nginx-frontend: kiszolgálja a HTML oldalt, az /api/\* és /health kéréseket továbbítja a backendnek.
- python-backend: a négy végpont (/api/message, /api/info, /api/compute, /health), 2–5 replika, ClusterIP Service és HPA.
- python-load-generator: ugyanaz az image, mint a backend, csak APP_MODE=load-generator módban. Folyamatosan hívja az /api/compute-ot.

## 2. Architektúra

![](screenshots/1.png)

Minden a ba64fc namespace-ben fut. Az Nginx és a load generator is a python-backend Service DNS-nevén éri el a backendet, nem pod IP-n.

## 3. Docker image készítése

A Python appot és az image-et a saját szerveremen futó LXC konténerben csináltam, mert a jump gépen nincs Docker. A fájlokat GitHubon keresztül vittem át a jump gépre.

Az app.py egy Flask alkalmazás a négy kért végponttal (/api/message, /api/info, /api/compute, /health). Ugyanez a fájl a load generator is, az APP_MODE környezeti változó dönti el, hogy server vagy load-generator módban indul.

Az image-et a docker build -t python-homework:1.0 . paranccsal buildeltem, majd felcímkéztem és feltöltöttem Docker Hubra:

![](screenshots/2.png)

## 4. Kubernetes telepítés

SSH-n beléptem a klaszterre, és megnéztem, melyik NodePortok foglaltak. Egy szabadot választottam (31602), a Python Service-nek pedig a 32126-os portot.

![](screenshots/3.png)

![](screenshots/4.png)

Leklónoztam a repót a saját mappámba, létrehoztam a namespace-t, majd telepítettem a backendet és az Nginxet:

![](screenshots/5.png)

Utána kipróbáltam a végpontokat a NodePorton keresztül:

![](screenshots/6.png)

Az /api/info két különböző hostname-et adott vissza (...-kv4vn és ...-n5lqw), tehát a Service elosztja a kéréseket a két pod között.

A böngészős tesztet SSH-tunnellel csináltam, mert a node-ok csak belső IP-n érhetők el. Ezután a http://localhost:8080 címen bejött az oldal.

![](screenshots/7.png)

![](screenshots/8.png)

### Frissítések

Nginx oldal. Az index.html-ben átírtam a “Page version: 1” sort 2-re, újrageneráltam a ConfigMapet, és alkalmaztam. Az Nginx image-et nem kellett újrabuildelni.

![](screenshots/9.png)

Python image. Az app.py-ban átírtam az üzenetet Hello from Python! (version 2.0)-ra, buildeltem és feltöltöttem a 2.0-s image-et, majd a Deploymentben átállítottam a taget:

docker build -t lvtars/megajanlottjegy:2.0 .  
docker push lvtars/megajanlottjegy:2.0

![](screenshots/10.png)

![](screenshots/11.png)

A podok egyesével cserélődtek: előbb elindult egy új, és csak utána állt le egy régi. A régi ReplicaSet 0 podra csökkent, az /api/message pedig már az új üzenetet adta.

Load generator konfiguráció. Ezt az 5. fejezet kísérleteinél csináltam. A ConfigMap módosítása, rollout restart, és a logban látszott az új beállítás.

## 5. Terhelésgenerálás

A load generator a load-generator-config ConfigMapből kapja a beállításait, és a python-backend Service-en keresztül hívja az /api/compute-ot. Négy paramétere van: BACKEND_URL, REQUEST_INTERVAL, COMPUTE_DURATION és CONCURRENT_REQUESTS. A kezdőértékek 1 s / 5 s / 3.

![](screenshots/12.png)

A kísérletekhez három ConfigMap-változatot csináltam a k8s/experiments/ mappában:

|        | Szünet | Számítás | Párhuzamos kérés |
|--------|--------|----------|------------------|
| low    | 10s    | 1s       | 1                |
| medium | 5s     | 3s       | 2                |
| high   | 1s     | 10s      | 10               |

Váltáskor újra kell indítani a load generatort, mert a ConfigMapből jövő környezeti változókat a futó konténer nem veszi át.

![](screenshots/13.png)

## 6. Erőforrás-kezelés

Mindhárom Deploymentnek beállítottam a requesteket és limiteket a feladatban megadott értékekre:

- backend: 100m/500m CPU, 128Mi/256Mi memória
- Nginx: 50m/250m, 64Mi/128Mi
- load generator: 50m/200m, 64Mi/128Mi

High terhelésnél a backend podok egyenként kb. 460m CPU-t használtak, a load generator 3m-et, az Nginx pedig 0-át.

![](screenshots/14.png)

**1. Mi a különbség a CPU request és limit között?**

A request a podnak garantált CPU, a scheduler ez alapján dönti el, melyik node-ra fér. A limit a felső határ, ennél többet nem használhat.

**2. Mi történik, ha a konténer több CPU-t akar a limitnél?**

Le lesz fojtva, vagyis lassabban fut, de nem áll le. Ez látszott is: a backend 500m alatt maradt.

**3. Mi történik, ha túllépi a memórialimitet?**

A kernel leöli (OOMKilled), és a Kubernetes újraindítja a konténert.

**4. Miért fontos a CPU request a HPA-nak?**

Mert a HPA a kihasználtságot a requesthez viszonyítva számolja. Request nélkül nem tudna számolni, és \<unknown\>-t mutatna.

**5. Melyik komponens használja a legtöbb CPU-t high terhelésnél?**

A Python backend, mert az számolja a prímeket. A load generator csak várja a válaszokat, az Nginxen pedig nem megy át a terhelés.

## 7. HPA

A k8s/python-hpa.yaml egy autoscaling/v2 HPA a python-backend Deploymentre: 2–5 replika, 50% CPU cél.

A HPA-t közben egy másik ablakban figyeltem:

![](screenshots/15.png)

a) low terhelés: a backend 2 replikán maradt, kb. 10% CPU-val.

![](screenshots/16.png)

b) a terhelés növelésére a CPU 160%-ra ugrott, és a HPA 2 → 4 → 5 replikára skálázott. High terhelésnél a CPU 400% fölé ment, a replikaszám pedig 5-nél megállt.

![](screenshots/17.png)

![](screenshots/18.png)

![](screenshots/19.png)

c) vissza low-ra: kb. 5 perc után a HPA visszament 2 replikára.

![](screenshots/20.png)

A HPA a CPU-kihasználtságot a requesthez viszonyítja: kihasználtság = tényleges CPU / CPU request. Ha az átlag 50% fölé megy, új podokat indít, legfeljebb 5-öt. Mivel a request kicsi, a backend hamar átlépi az 50%-ot, és mivel a limit 500m, egy pod nem tudja egyedül elvinni a terhelést.

## 8. Hibatűrés

Töröltem egy Python podot, majd az Nginx podot is. A Kubernetes mindkettő helyére pár másodperc alatt újat indított.

![](screenshots/21.png)

A törölt pod helyett új pod jött létre, a másik végig futott, így a backend közben is válaszolt. A HPA replikaszáma 2 maradt.

![](screenshots/22.png)

Az új Nginx pod 3 másodperc alatt elindult, és az oldal újra elérhető lett.

**Mi a Deployment szerepe?**

Leírja, hogy melyik image fusson, hány replikában és milyen beállításokkal. A podokat ReplicaSeteken keresztül kezeli, és új verziónál új ReplicaSetet hoz létre, amire fokozatosan átteszi a podokat (rolling update).

**Mi a ReplicaSet szerepe?**

Gondoskodik arról, hogy mindig a kívánt számú pod fusson. Ha kevesebb van, újat indít, ha több, töröl.

**Mi a Service szerepe?**

A podok minden indításkor új nevet és IP-t kapnak. A Service állandó IP-t és DNS-nevet ad nekik (pl. python-backend), és elosztja köztük a forgalmat. A ClusterIP csak a klaszteren belül érhető el, a NodePort kívülről is.

**Miért nem rontja el véglegesen az alkalmazást egy pod törlése?**

Mert a kívánt állapot a Deploymentben és a ReplicaSetben van, nem a podban. A ReplicaSet észreveszi, hogy hiányzik egy pod, és újat indít, közben a többi replika kiszolgálja a kéréseket.

**Mi történik a HPA replikaszámával, ha törlünk egy Python podot?**

Semmi. A replikaszám a Deploymentben marad, a ReplicaSet csak pótolja a hiányzó podot. Nálam a HPA végig 2 replikát mutatott.

## 9. Helm

Az összes erőforrást betettem egy Helm chartba (helm/webapp, név: ba64fchw). Minden fontos beállítás a values.yaml-ban van. A telepítést a deploy.sh végzi. Először ellenőrzi, hogy van-e Helm, ha még nincs release, helm install --create-namespace-szel telepít, ha van, helm upgrade-et futtat, a végén pedig kiírja a státuszt. Az upgrade --force-conflicts kapcsolóval fut, mert a replikaszámot a HPA kezeli, és nélküle a Helm ütközést jelezne.

Előtte töröltem a manifestekkel telepített erőforrásokat, mert a Helm nem veszi át őket.

![](screenshots/23.png)

![](screenshots/24.png)

![](screenshots/25.png)

Upgrade. A values.yaml-ban a requestInterval-t 1-ről 3-ra átírtam, és újra futtattam a ./deploy.sh-t. A release a 2. revízióra frissült, és a load generator logjában már “interval=3.0s” szerepelt. A pod magától újraindult, mert a template-ben van egy checksum/config annotáció, ami a ConfigMap változásakor megváltozik.

![](screenshots/26.png)

![](screenshots/27.png)

Uninstall. A helm uninstall törölte a chart összes erőforrását (Deploymentek, Service-ek, ConfigMapek, HPA). A namespace megmaradt, mert azt nem a chart hozta létre, hanem a --create-namespace. Utána a ./deploy.sh gond nélkül újratelepítette az alkalmazást.

![](screenshots/28.png)

## 10. Tesztek eredményei

A feladat 10.1 pontjának mind a 16 tesztje sikeres volt.

|     | Teszt                | Eredmény                              |
|-----|----------------------|---------------------------------------|
| 1   | Frontend elérése     | Megjelenik a HTML oldal               |
| 2   | /api/message         | JSON válasz                           |
| 3   | /api/info többször   | 2 különböző hostname                  |
| 4   | /api/compute         | 10s számítás lefut                    |
| 5   | Backend replikák     | 2 pod fut                             |
| 6   | Erőforrás használat  | kubectl top működik                   |
| 7   | Terhelés növelése    | A backend CPU-ja kb. 460m-re nő       |
| 8   | HPA felskálázás      | 2 → 5-re növekszik, de fölé nem megy  |
| 9   | Terhelés csökkentése | Vissza 2 replikára                    |
| 10  | Python pod törlése   | Új pod indul                          |
| 11  | Nginx pod törlése    | Új pod indul                          |
| 12  | ConfigMap módosítása | Új oldal, új load generator beállítás |
| 13  | Image frissítése     | Rolling update 1.0 → 2.0              |
| 14  | Helm telepítés       | Minden erőforrás létrejön             |
| 15  | Helm upgrade         | Az új érték érvénybe lép              |
| 16  | Helm uninstall       | A release törlődik                    |

## Takarítás

A végén töröltem mindent, amit létrehoztam. A namespace-t külön kellett törölni, mert a helm uninstall nem törli.

![](screenshots/29.png)
