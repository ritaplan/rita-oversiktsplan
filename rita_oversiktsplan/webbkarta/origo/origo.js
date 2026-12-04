// Textkartan i Origo: Origos karta (bakgrund och planens lager från GeoServer) med planhandlingens text bredvid.
// Texten väljer temats lager i GeoServer (teman.json: tema -> lagernamn) och markerar avsnittets objekt ovanpå.
// Ett vanligt skript efter textkarta.js (window.Textkarta), som textkartan.
(() => {
"use strict";
const { start, reportFailure } = window.Textkarta;

const BOUNDARY = "plangeometri";

function origoMap() {
  return new Promise((resolve, reject) => {
    const origo = Origo("index.json");
    origo.on("load", async (viewer) => {
      window.origoViewer = viewer; // för felsökning
      try {
        // Lagret och objekten som läggs i kartan måste vara Origos egen OpenLayers (samma som kartan). Stilarna och
        // teckenförklaringen tas ur webbkartans nyare OpenLayers: dess ritare läser inte Origos äldre stilar
        // (Stroke.getOffset saknas där).
        const own = Origo.ol;
        Object.assign(window.ol, { layer: own.layer, source: own.source, format: own.format });
        // Bakgrundskartan alltid nedtonad, som i webbkartan (klassen bakgrund i textkarta.css: grå och blek). Origos
        // bakgrundslager delar ritytan med planens lager, så det byts mot ett eget lager med egen klass.
        const map = viewer.getMap();
        for (const background of map.getLayers().getArray().filter((l) => l.get("group") === "background")) {
          map.removeLayer(background);
        }
        map.getLayers().insertAt(0, new own.layer.Tile({ source: new own.source.OSM(), className: "bakgrund" }));
        // planens lager är ett enda WMS-lager i Origo; temat byter vilka tabeller GeoServer ritar (ritordningen
        // ur teman.json: ytor, linjer, punkter och planens gräns överst)
        const setup = await (await fetch("teman.json", { cache: "no-cache" })).json();
        // Origo tar bort arbetsytan ur lagrets namn (oversiktsplan:innehall_op_… blir innehall_op_…)
        const layer = viewer.getLayer(setup.lager) || viewer.getLayer(setup.lager.split(":").pop());
        if (!layer) throw new Error(`Origo saknar lagret ${setup.lager}`);
        const all = Object.values(setup.teman).flat();
        const onTheme = (theme) => {
          const wanted = new Set(theme ? [...(setup.teman[theme] || []), ...(setup.teman[BOUNDARY] || [])] : all);
          const names = setup.ordning.filter((name) => wanted.has(name));
          // GeoServer ritar stilarna utan etiketter (stilarna i paketets mapp geoserver/: <lager>_utan_text); namnen ritar textkartan,
          // annars blir de dubbla. Planens gräns har ingen text och behåller sin stil ("").
          const boundary = new Set(setup.teman[BOUNDARY] || []);
          const styles = names.map((name) => (boundary.has(name) ? "" : `${name}_utan_text`));
          layer.getSource().updateParams({ LAYERS: names.join(","), STYLES: styles.join(",") });
        };
        // Texten med temat börjar till höger om Origos zoomknappar (överst i kartan, ovanför +)
        const heading = document.getElementById("kartrubrik");
        const placeHeading = () => {
          const button = document.querySelector("#app-wrapper .o-zoom-in");
          if (!button) return;
          const area = document.getElementById("kartdel").getBoundingClientRect();
          const box = button.getBoundingClientRect();
          heading.style.left = `${Math.round(box.right - area.left + 8)}px`;
          // Hela planen står under – (där Origos knapp för stor karta stod; den döljs i origo.css)
          const minus = document.querySelector("#app-wrapper .o-zoom-out");
          if (minus) {
            const below = minus.getBoundingClientRect();
            const kartdel = document.getElementById("kartdel");
            kartdel.style.setProperty("--hela-topp", `${Math.round(below.bottom + (below.top - box.bottom) - area.top)}px`);
            kartdel.style.setProperty("--hela-vanster", `${Math.round(below.left - area.left)}px`);
          }
        };
        placeHeading();
        new ResizeObserver(placeHeading).observe(document.getElementById("kartdel"));
        resolve({ map: viewer.getMap(), onTheme, symbols: false, labels: true });
      } catch (error) {
        reject(error);
      }
    });
  });
}

start({ createMap: origoMap }).catch(reportFailure);
})();
