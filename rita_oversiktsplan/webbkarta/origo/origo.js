// Textkartan i Origo: Origos karta (bakgrund och planens lager från GeoServer) med planhandlingens text bredvid.
// Texten väljer temats lager i GeoServer (teman.json: tema -> lagernamn) och markerar avsnittets objekt ovanpå.
// Ett vanligt skript efter textkarta.js (window.Textkarta), som textkartan.
(() => {
"use strict";
const { start, reportFailure, checkChanged, wmsParams } = window.Textkarta;

const MAP_LABEL = "Karta över planen. Flytta med piltangenterna, zooma med plus och minus.";

// Kartan går att flytta och zooma med tangentbordet (pilarna, + och −) när den har fokus, som webbkartans egen karta:
// den får en tabbstopp och en beskrivning. Origo lyssnar på tangenterna i hela sidan och har inte OpenLayers
// tangentbordsstyrning, så den läggs till här och gäller bara när kartan själv har fokus (inte när man läser texten).
function allowKeyboard(map, ol) {
  const target = map.getTargetElement();
  target.tabIndex = 0;
  target.setAttribute("role", "region");
  target.setAttribute("aria-label", MAP_LABEL);
  const onMap = ({ originalEvent: key }) => key.target === target
    && !key.altKey && !key.ctrlKey && !key.metaKey && !key.shiftKey;
  map.addInteraction(new ol.interaction.KeyboardPan({ condition: onMap }));
  map.addInteraction(new ol.interaction.KeyboardZoom({ condition: onMap }));
}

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
        // Bakgrundskartan (OpenStreetMap eller en WMS, se index.json) alltid nedtonad, som i webbkartan (klassen
        // bakgrund i textkarta.css: grå och blek). Origos bakgrundslager delar ritytan med planens lager, så det byts
        // mot ett lager av samma slag, med samma källa och en egen klass.
        const map = viewer.getMap();
        allowKeyboard(map, own);
        const backgrounds = map.getLayers().getArray().filter((l) => l.get("group") === "background");
        backgrounds.forEach((background, i) => {
          map.removeLayer(background);
          const copy = new background.constructor({ source: background.getSource(), className: "bakgrund",
            visible: background.getVisible() });
          map.getLayers().insertAt(i, copy);
        });
        // planens lager är ett enda WMS-lager i Origo; temat byter vilka tabeller GeoServer ritar (ritordningen
        // ur teman.json: ytor, linjer, punkter och planens gräns överst)
        const setup = await (await fetch("teman.json", { cache: "no-cache" })).json();
        if (checkChanged) checkChanged(setup.kontroll); // väntar inte: en upplysning om planen ändrats efter exporten
        // Origo tar bort arbetsytan ur lagrets namn (oversiktsplan:innehall_op_… blir innehall_op_…)
        const layer = viewer.getLayer(setup.lager) || viewer.getLayer(setup.lager.split(":").pop());
        if (!layer) throw new Error(`Origo saknar lagret ${setup.lager}`);
        // temat och det som är släckt i teckenförklaringen avgör vad GeoServer ritar (Textkarta.wmsParams)
                let theme;
        let hidden = [];
        let legend = [];
        const update = () => layer.getSource().updateParams(wmsParams(setup, theme, hidden, legend));
        const onTheme = (chosen) => { theme = chosen; update(); };
        const onHidden = (entries, rows) => { hidden = entries; legend = rows; update(); };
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
        // Teckenförklaringen står ovanför Origos skalstock, var den än hamnar: Origo placerar och fyller den olika efter
        // fönsterbredd, typsnitt och skalning, så ett fast avstånd räckte inte alltid (skalstocken täckte
        // teckenförklaringen). Den står aldrig lägre än förvalet i textkarta.css (1,8rem).
        const kartdel = document.getElementById("kartdel");
        const placeLegend = () => {
          const scale = document.querySelector("#app-wrapper .ol-scale-line");
          const box = scale && scale.getBoundingClientRect();
          if (!box || !box.height) return;
          const least = 1.8 * parseFloat(getComputedStyle(document.documentElement).fontSize);
          const above = kartdel.getBoundingClientRect().bottom - box.top + 6;
          const value = `${Math.round(Math.max(least, above))}px`;
          if (kartdel.style.getPropertyValue("--tecken-botten") !== value) kartdel.style.setProperty("--tecken-botten", value);
        };
        const placeAll = () => { placeHeading(); placeLegend(); };
        placeAll();
        new ResizeObserver(placeAll).observe(kartdel);
        // skalstocken ändras (text, bredd, läge) när kartan ritas
        map.on("rendercomplete", placeLegend);
        map.on("moveend", placeLegend);
        resolve({ map: viewer.getMap(), onTheme, onHidden, symbols: false, labels: true });
      } catch (error) {
        reject(error);
      }
    });
  });
}

start({ createMap: origoMap }).catch(reportFailure);
})();
