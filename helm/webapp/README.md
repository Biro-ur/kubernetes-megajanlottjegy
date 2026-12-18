# Helm chart: ba64fchw

A teljes alkalmazást telepíti: Python backend (Deployment, Service, HPA), Nginx frontend (Deployment, NodePort Service, ConfigMap) és load generator (Deployment, ConfigMap).

Használat:

    helm lint ./helm/webapp
    helm template webapp ./helm/webapp --namespace ba64fc
    ./deploy.sh
    helm uninstall webapp -n ba64fc

Minden fontos beállítás a values.yaml-ban van: image és tag, replikaszámok, requestek és limitek, HPA (2–5 replika, 50% CPU), NodePort (31602) és a load generator paraméterei (1 s / 5 s / 3).

A files/index.html az Nginx oldal másolata, mert a Helm csak a chart mappáján belüli fájlokat tudja beolvasni.
