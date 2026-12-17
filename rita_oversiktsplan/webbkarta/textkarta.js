// Webbkarta där texten styr kartan – Rita Översiktsplan (prov).
//
// Planhandlingens text visas till vänster och kartan till höger. Texten är gjord direkt ur Word-dokumentet
// (planhandling.html); varje rubrik med ett bokmärke op_… är ett avsnitt (<section id="op_…">). Det avsnitt som ligger
// vid läslinjen styr kartan: kartan zoomar till objekten som avsnittet är kopplat till, markerar dem, och
// lagerpanelen (som också är teckenförklaringen) visar vad som är tänt. Ett klick i kartan visar objektet och länkar till avsnitten.
//
// Data: plan.json från Rita Översiktsplan (objekten i EPSG:3857 med symbolerna ur QGIS, avsnitten med rubrik och
// kopplade objekt). Kartan är OpenLayers (global `ol`).
//
// Allt som rör en karta går genom `createTextMap(map, …)`, så att samma kod kan sättas in i Origo eller Hajk, som
// också använder OpenLayers. `start({ createMap })` tar en annan karta (origo.js gör så: kartan i Origo, symbolerna
// från GeoServer), och kartan får då vilken projektion som helst: objekten räknas om från EPSG:3857.
//
// Ett vanligt skript, inte en modul, så att sidan också går att öppna direkt från disken (file://): webbläsare kör
// inga moduler och hämtar inga filer därifrån. Planens data och text finns därför också i plan.js
// (window.RITA_DATA = { plan, text }); utan den hämtas plan.json och planhandling.html. Det som andra sidor behöver
// finns i window.Textkarta.
(() => {
"use strict";


const MM = 96 / 25.4; // pixlar per millimeter på skärmen
let highlight = "#e2553a"; // markeringen i kartan: accentfärgen (Gummiband om ingen egen är vald)
const READING_LINE = 0.25; // avsnittet som korsar den här höjden i textrutan (andel uppifrån) är det man läser
const MAX_ZOOM = 15; // ungefär 1:17 000: en översiktsplan ska inte läsas som en detaljkarta
// Den som har valt minskad rörelse i datorns inställningar får kartan och texten att hoppa direkt i stället för att glida.
const LESS_MOTION = window.matchMedia("(prefers-reduced-motion: reduce)");
const glide = () => (LESS_MOTION.matches ? 0 : 600); // millisekunder för kartans förflyttning
const smooth = () => (LESS_MOTION.matches ? "auto" : "smooth"); // hur texten rullar
const PREFIX = "op_";
const BOUNDARY = "plangeometri"; // planens gräns, inget tema
const LAND_USE = "markochvattenanvandning"; // har användningsstatus (befintlig, utvecklad, ny)
const WHOLE_PLAN = 0.9; // innehåll som är minst så här brett och högt som planen gäller hela planområdet
// Kapitelrubriker som betyder ett tema fast kategorin i ÖP-katalogen heter något annat
const THEME_HEADINGS = {
  riksintressenop: ["Riksintressen", "Riksintresse"],
  lis: ["Landsbygdsutveckling i strandnära lägen", "Landsbygdsutveckling i strandnära läge"],
  klimatrelateradrisk: ["Klimatrelaterad risk"],
  lansstyrelsensinvandning: ["Länsstyrelsens invändning"],
};
const DEFAULT_THEME = "markochvattenanvandning"; // vinner efter kapitlets tema när ett avsnitt har lika många i flera
// Etiketter med objektets namn: utvecklingsinriktningen och det som avsnittet handlar om alltid, ytor när namnet
// ryms i ytan, linjer och punkter från ungefär 1:100 000 (upplösning i meter per pixel i Web Mercator).
const ALWAYS_LABELLED = "utvecklingsinriktning";
const LABEL_RESOLUTION = 30;

// Etiketten för ett objekt: vit gloria, fet när objektet hör till avsnittet. Linjer får texten längs linjen.
function labelStyle(feature, resolution, highlighted) {
  const name = feature.get("namn");
  if (!name || feature.get("grupp") === BOUNDARY) return null;
  const kind = feature.getGeometry().getType();
  const line = kind.includes("LineString");
  const point = kind.includes("Point");
  // en yta får sitt namn när namnet ryms i ytan (overflow), linjer och punkter först inzoomat
  const small = (line || point) && resolution > LABEL_RESOLUTION;
  if (!highlighted && feature.get("grupp") !== ALWAYS_LABELLED && small) return null;
  return new ol.style.Style({
    zIndex: highlighted ? 200 : 100, // det markerade namnet vinner när etiketter krockar
    text: new ol.style.Text({
      text: name,
      font: `${highlighted ? "600 " : ""}12px system-ui, "Segoe UI", sans-serif`,
      fill: new ol.style.Fill({ color: "#16181a" }),
      stroke: new ol.style.Stroke({ color: "rgba(255, 255, 255, .92)", width: 3.5 }),
      placement: line ? "line" : "point",
      overflow: highlighted || feature.get("grupp") === ALWAYS_LABELLED, // annars bara om namnet ryms i ytan
      offsetY: point ? -14 : 0,
      maxAngle: Math.PI / 5,
    }),
  });
}
const normalize = (text) => (text || "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();

// -- symbolerna ---------------------------------------------------------------------------------------------------
function rgba(color, factor = 1) {
  const [r, g, b, a] = color;
  return `rgba(${r},${g},${b},${Math.round(a * factor * 1000) / 1000})`;
}

function svgUrl(text) {
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(text);
}

function pointImage(part, factor) {
  const size = part.storlek * MM;
  const radius = size / 2;
  const fill = new ol.style.Fill({ color: rgba(part.farg, factor) });
  const stroke = part.kantbredd > 0 ? new ol.style.Stroke({ color: rgba(part.kant, factor), width: part.kantbredd * MM })
    : undefined;
  const rotation = (part.vinkel || 0) * Math.PI / 180;
  switch (part.form) {
    case "square":
      return new ol.style.RegularShape({ points: 4, radius: radius * Math.SQRT2, angle: Math.PI / 4, rotation, fill, stroke });
    case "triangle":
      return new ol.style.RegularShape({ points: 3, radius: radius * 1.15, rotation, fill, stroke });
    case "star":
      return new ol.style.RegularShape({ points: 5, radius: radius * 1.1, radius2: radius * 0.45, rotation, fill, stroke });
    case "cross":
      return new ol.style.RegularShape({ points: 4, radius, radius2: 0, rotation,
        stroke: new ol.style.Stroke({ color: rgba(part.kant, factor), width: Math.max(part.kantbredd, 0.6) * MM }) });
    default:
      return new ol.style.Circle({ radius, fill, stroke });
  }
}

// Bården innanför kanten (överläggens ytor): en bred linje som bara syns på insidan, som QGIS förskjutna linje.
function bandStyle(part, factor) {
  const width = part.bredd * MM;
  const dash = part.streck.map((d) => d * MM);
  return new ol.style.Style({
    renderer(coordinates, state) {
      const ctx = state.context;
      const polygons = state.geometry.getType() === "MultiPolygon" ? coordinates : [coordinates];
      ctx.save();
      ctx.beginPath();
      for (const polygon of polygons) {
        for (const ring of polygon) {
          ring.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
          ctx.closePath();
        }
      }
      ctx.clip("evenodd");
      ctx.strokeStyle = rgba(part.farg, factor);
      ctx.lineWidth = 2 * width * state.pixelRatio;
      ctx.setLineDash(dash.map((d) => d * state.pixelRatio));
      ctx.lineJoin = "miter";
      ctx.stroke();
      ctx.restore();
    },
  });
}

// Pilspetsar i linjens början eller slut (utvecklingsinriktningen).
function arrowStyles(part, geometry, factor) {
  const lines = geometry.getType() === "MultiLineString" ? geometry.getLineStrings() : [geometry];
  const styles = [];
  for (const line of lines) {
    const c = line.getCoordinates();
    if (c.length < 2) continue;
    const [tip, before] = part.ande === "slut" ? [c[c.length - 1], c[c.length - 2]] : [c[0], c[1]];
    const direction = Math.atan2(tip[1] - before[1], tip[0] - before[0]);
    styles.push(new ol.style.Style({
      geometry: new ol.geom.Point(tip),
      image: new ol.style.RegularShape({
        points: 3, radius: part.storlek * MM / 2, rotation: Math.PI / 2 - direction,
        fill: new ol.style.Fill({ color: rgba(part.farg, factor) }),
      }),
      zIndex: 3,
    }));
  }
  return styles;
}

const LAYER_ORDER = { yta: 0, linje: 2, punkt: 3 };

// När en annan tjänst ritar symbolerna: osynligt (men klickbart) och markeringen.
const INVISIBLE = "rgba(255,255,255,0.01)";
function hitStyles(geometry, highlighted) {
  const kind = geometry.getType();
  const styles = [kind.endsWith("Point")
    ? new ol.style.Style({ image: new ol.style.Circle({ radius: 8, fill: new ol.style.Fill({ color: INVISIBLE }) }) })
    : kind.endsWith("LineString")
    ? new ol.style.Style({ stroke: new ol.style.Stroke({ color: INVISIBLE, width: 8 }) })
    : new ol.style.Style({ fill: new ol.style.Fill({ color: INVISIBLE }) })];
  if (highlighted) {
    styles.push(new ol.style.Style(kind.endsWith("Point")
      ? { image: new ol.style.Circle({ radius: 9, stroke: new ol.style.Stroke({ color: highlight, width: 2.5 }) }) }
      : { stroke: new ol.style.Stroke({ color: highlight, width: 2.5 }) }));
  }
  return styles;
}

function featureStyles(props, geometry, { factor = 1, highlighted = false, legend = false, svgs = {} } = {}) {
  const isArea = geometry.getType().endsWith("Polygon");
  const base = (LAYER_ORDER[props.geometri] ?? 1) + (props.grupp === "markochvattenanvandning" ? 0 : 0.5);
  const styles = [];
  let hasFill = false;
  for (const part of props.symbol) {
    if (part.typ === "yta") {
      hasFill = true;
      styles.push(new ol.style.Style({ fill: new ol.style.Fill({ color: rgba(part.farg, factor) }), zIndex: base }));
    } else if (part.typ === "linje") {
      if (isArea && part.inat > 0 && !legend) {
        const band = bandStyle(part, factor);
        band.setZIndex(base);
        styles.push(band);
      } else {
        styles.push(new ol.style.Style({
          stroke: new ol.style.Stroke({ color: rgba(part.farg, factor), width: Math.max(part.bredd * MM, 0.5),
            lineDash: part.streck.length ? part.streck.map((d) => d * MM) : undefined,
            lineCap: part.streck.length ? "butt" : "round" }),
          zIndex: base,
        }));
      }
    } else if (part.typ === "punkt") {
      styles.push(new ol.style.Style({ image: pointImage(part, factor), zIndex: base }));
    } else if (part.typ === "svg" && svgs[part.svg]) {
      styles.push(new ol.style.Style({
        image: new ol.style.Icon({ src: svgUrl(svgs[part.svg]), width: part.storlek * MM, height: part.storlek * MM,
          opacity: factor, rotation: (part.vinkel || 0) * Math.PI / 180 }),
        zIndex: base,
      }));
    } else if (part.typ === "pil" && !legend) {
      styles.push(...arrowStyles(part, geometry, factor));
    }
  }
  if (isArea && !hasFill) {
    // osynlig fyllning, så att man kan klicka inuti ytor som bara har kant
    styles.push(new ol.style.Style({ fill: new ol.style.Fill({ color: "rgba(255,255,255,0.01)" }), zIndex: base }));
  }
  if (highlighted) {
    const ring = geometry.getType().endsWith("Point")
      ? { image: new ol.style.Circle({ radius: 9, stroke: new ol.style.Stroke({ color: highlight, width: 2.5 }) }) }
      : { stroke: new ol.style.Stroke({ color: highlight, width: 2.5 }) };
    styles.push(new ol.style.Style({ ...ring, zIndex: 10 }));
  }
  return styles;
}

// -- kartan -------------------------------------------------------------------------------------------------------
// Med ``symbols: false`` ritar en annan tjänst symbolerna (GeoServer, via ``onTheme(tema)`` som tänder temats lager):
// lagret här ritar då bara markeringen, och osynliga ytor så att objekten går att klicka på.
function createTextMap(map, data, { onChoose = () => {}, onTheme = null, onHidden = null, symbols = true,
  labels: withLabels = true } = {}) {
  const projection = map.getView().getProjection();
  const mercator = projection.getCode() === "EPSG:3857";
  const format = new ol.format.GeoJSON();
  const source = new ol.source.Vector({
    features: format.readFeatures(data.objekt, { dataProjection: "EPSG:3857", featureProjection: projection }),
  });
  // manual: lagren (teckenförklaringens rader, legendKey) som läsaren själv har tänt (true) eller släckt (false) i
  // lagerpanelen. Det gäller i alla teman, tills läsaren återställer till vyn (resetLayers).
  const state = { section: null, theme: undefined, ids: new Set(), manual: new Map() };
  const legend = data.teckenforklaring || [];
  // Vyn: planens gräns syns i alla teman, och annars temats innehåll (utan tema, när planen saknar teman: allt).
  const inView = (group) => !state.theme || group === state.theme || group === BOUNDARY;
  // Ett lager syns om det hör till vyn, eller om läsaren har tänt det; det läsaren har släckt syns inte.
  const isShown = (props) => {
    const key = legendKey(props);
    return state.manual.has(key) ? state.manual.get(key) : inView(props.grupp);
  };
  // Det som inte syns går inte heller att klicka på och markeras inte.
  const inTheme = (feature) => isShown(feature.getProperties());
  const layer = new ol.layer.Vector({
    source,
    style: (feature) => {
      if (!inTheme(feature)) return null;
      const id = feature.get("id");
      const inSection = state.ids.has(id); // markeras; resten av temat ritas som vanligt
      if (!symbols) return hitStyles(feature.getGeometry(), inSection);
      return featureStyles(feature.getProperties(), feature.getGeometry(),
        { highlighted: inSection, svgs: data.svg });
    },
  });
  if (!symbols) layer.setZIndex(100); // ovanpå tjänstens lager
  map.addLayer(layer);
  // Etiketterna i ett eget lager som tar bort texter som krockar (declutter), så att symbolerna aldrig försvinner.
  // Med ``labels: "markerade"`` (när tjänsten har egna etiketter) bara namnen på det avsnittet handlar om, i alla skalor
  // och ovanpå markeringen: tjänstens etikett hamnar under markeringen och går inte att läsa. Bäst är att tjänsten
  // ritar utan etiketter och att alla namn ritas här (``labels: true``), annars blir det markerade namnet dubbelt.
  const onlyHighlighted = withLabels === "markerade";
  const labels = new ol.layer.Vector({
    source,
    declutter: true,
    style: (feature, resolution) => {
      const highlighted = state.ids.has(feature.get("id"));
      if (!inTheme(feature) || (onlyHighlighted && !highlighted)) return null;
      return labelStyle(feature, resolution, highlighted);
    },
  });
  if (onlyHighlighted || !symbols) labels.setZIndex(101); // ovanpå markeringen och tjänstens lager
  if (withLabels) map.addLayer(labels);
  const fullExtent = (mercator && data.utbredning) || source.getExtent();
  // inte närmare än ungefär 1:17 000 (zoomnivå 15 i webbkartans egen karta, samma markavstånd i Sverige annars)
  const limit = mercator ? { maxZoom: MAX_ZOOM } : { minResolution: 2.4 };

  function fitFeatures(features) {
    const extent = ol.extent.createEmpty();
    features.forEach((f) => ol.extent.extend(extent, f.getGeometry().getExtent()));
    return extent;
  }

  // Visar temat och markerar avsnittets objekt i temat. Returnerar de markerade objekten.
  function show(section, theme = state.theme) {
    if (section === state.section && theme === state.theme) return null;
    const newTheme = theme !== state.theme;
    state.section = section;
    state.theme = theme;
    if (newTheme) {
      if (onTheme) onTheme(theme);
      tellHidden();
    }
    const wanted = new Set(section ? section.objekt : []);
    const features = source.getFeatures().filter((f) => wanted.has(f.get("id")) && inTheme(f));
    state.ids = new Set(features.map((f) => f.get("id")));
    layer.changed();
    labels.changed();
    state.extent = features.length ? fitFeatures(features) : fullExtent;
    if (visible()) map.getView().fit(state.extent, { padding: [90, 40, 60, 40], ...limit, duration: glide() });
    return features;
  }
  // En infälld karta (ingen storlek) zoomas inte: den zoomar till avsnittet när den fälls ut igen (refit).
  function visible() {
    const part = document.getElementById("kartdel"); // Hajks karta ligger i en iframe i kartdelen
    if (part && !part.offsetWidth) return false;
    const target = map.getTargetElement();
    return Boolean(target && target.offsetWidth > 0 && target.offsetHeight > 0);
  }
  function refit() {
    if (!visible()) return;
    map.updateSize();
    map.getView().fit(state.extent || fullExtent, { padding: [90, 40, 60, 40], ...limit });
  }

  // Temat för ett avsnitt efter de kopplade objekten: den kategori som har flest av dem. Blir det lika (en plats som
  // finns i flera kategorier, som Hamnen) vinner den första i ``preferred`` (kapitlets tema, sedan temanas ordning).
  function themeOf(ids, preferred = []) {
    const count = new Map();
    for (const feature of source.getFeatures()) {
      const group = feature.get("grupp");
      if (group !== BOUNDARY && ids.includes(feature.get("id"))) count.set(group, (count.get(group) || 0) + 1);
    }
    if (!count.size) return null;
    const most = Math.max(...count.values());
    const tied = [...count.keys()].filter((group) => count.get(group) === most);
    return preferred.find((group) => tied.includes(group)) || tied[0];
  }

  // Temat som avsnittet är kopplat till i sin helhet (allt i temat, minst två objekt, och inget annat), eller null.
  // Ett sådant avsnitt visar hela temat, som en rubrik som heter som temat, i stället för att markera allt.
  function wholeThemeOf(ids) {
    const group = themeOf(ids);
    if (!group) return null;
    const members = source.getFeatures().filter((f) => f.get("grupp") === group).map((f) => f.get("id"));
    const others = source.getFeatures().some((f) => f.get("grupp") !== group && f.get("grupp") !== BOUNDARY
      && ids.includes(f.get("id")));
    return members.length > 1 && !others && members.every((id) => ids.includes(id)) ? group : null;
  }

  // Det som gäller hela planområdet (planens gräns, och innehåll som täcker nästan hela planen) går inte att välja
  // i kartan: ett klick var som helst skulle annars alltid träffa det.
  const fullWidth = ol.extent.getWidth(fullExtent);
  const fullHeight = ol.extent.getHeight(fullExtent);
  const coversPlan = (feature) => {
    const extent = feature.getGeometry().getExtent();
    return ol.extent.getWidth(extent) >= WHOLE_PLAN * fullWidth && ol.extent.getHeight(extent) >= WHOLE_PLAN * fullHeight;
  };
  const choosable = (feature) => feature.get("grupp") !== BOUNDARY && !coversPlan(feature);
  map.on("singleclick", (event) => {
    const found = map.getFeaturesAtPixel(event.pixel, { hitTolerance: 4, layerFilter: (l) => l === layer })
      .filter(choosable);
    onChoose(found.map((f) => f.getProperties()), event.coordinate);
  });
  map.on("pointermove", (event) => {
    if (event.dragging) return;
    const hit = map.getFeaturesAtPixel(event.pixel, { hitTolerance: 4, layerFilter: (l) => l === layer })
      .some(choosable);
    map.getTargetElement().style.cursor = hit ? "pointer" : "";
  });

  // Hela planområdet i kartan.
  function showAll() {
    state.extent = fullExtent;
    if (visible()) map.getView().fit(fullExtent, { padding: [90, 40, 60, 40], duration: glide() });
  }

  // En annan tjänst som ritar symbolerna (GeoServer) får veta vad som inte syns genom ``onHidden(entries, legend)``:
  // teckenförklaringens rader som inte syns just nu (utanför vyn eller släckta) och hela teckenförklaringen. Den
  // anropas när temat byts och när läsaren tänder eller släcker något.
  function tellHidden() {
    if (onHidden) onHidden(legend.filter((e) => !isShown(e)), legend);
  }
  function redraw() {
    tellHidden();
    // det markerade följer med: ett släckt objekt markeras inte, ett tänt i avsnittet gör det
    const wanted = new Set(state.section ? state.section.objekt : []);
    state.ids = new Set(source.getFeatures().filter((f) => wanted.has(f.get("id")) && inTheme(f)).map((f) => f.get("id")));
    layer.changed();
    labels.changed();
  }

  // Tänder (``visible``) eller släcker lagren ``keys`` (legendKey). Det som blir som i vyn glöms, så att det följer
  // vyn igen när temat byts.
  function setShown(entries, visible) {
    for (const entry of entries) {
      const key = legendKey(entry);
      if (visible === inView(entry.grupp)) state.manual.delete(key);
      else state.manual.set(key, visible);
    }
    redraw();
  }
  // Tillbaka till vyn: det temat visar, inget eget tänt eller släckt.
  function resetLayers() {
    state.manual.clear();
    redraw();
  }
  // antalet lager som syns annorlunda än i vyn med valen ``manual`` (ett tänt lager i temat som sedan visas räknas
  // inte)
  const changedLayers = (manual = state.manual) => [...manual]
    .filter(([key, visible]) => visible !== inView(key.split("|")[0])).length;

  return { layer, source, show, showAll, refit, themeOf, wholeThemeOf, fullExtent, theme: () => state.theme,
    isShown, inView, setShown, resetLayers, changedLayers,
    sectionsFor: (id) => data.avsnitt.filter((s) => s.objekt.includes(id)) };
}

// En rad i teckenförklaringen: kategori, värde och geometri (samma nyckel för objekten i kartan).
function legendKey(props) {
  return `${props.grupp}|${props.varde || ""}|${props.geometri || ""}`;
}

// Parametrarna till GeoServer för Origo- och Hajk-sidan, där GeoServer ritar planens symboler i ETT WMS-lager:
// temats tabeller (LAYERS, i ritordningen ur setup.ordning, planens gräns alltid med), stilarna utan etiketter
// (<lager>_utan_text; namnen ritar textkartan, annars blir de dubbla; planens gräns behåller sin stil "") och ett
// filter per lager för det som är släckt i teckenförklaringen (CQL_FILTER, samma ordning som LAYERS). Ett lager där
// allt är släckt hämtas inte alls. ``setup`` är teman.json/hajk.json, ``hidden`` de släckta raderna.
function wmsParams(setup, theme, hidden = [], legend = []) {
  const boundary = new Set(setup.teman[BOUNDARY] || []);
  const info = setup.lagerinfo || {};
  const wanted = new Set(theme ? [...(setup.teman[theme] || []), ...boundary] : Object.values(setup.teman).flat());
  const rowsIn = (rows, name) => rows.filter((e) => info[name] && e.grupp === info[name].grupp
    && (e.geometri || "") === info[name].geometri);
  const allHidden = (name) => {
    const rows = rowsIn(legend, name);
    return rows.length > 0 && rowsIn(hidden, name).length >= rows.length;
  };
  const filterFor = (name) => {
    const off = rowsIn(hidden, name);
    if (!off.length) return "INCLUDE";
    const field = `"${info[name].falt.replace(/"/g, '""')}"`;
    const quoted = off.filter((e) => e.varde).map((e) => `'${e.varde.replace(/'/g, "''")}'`);
    const keep = [];
    if (quoted.length) keep.push(`(${field} IS NULL OR ${field} NOT IN (${quoted.join(",")}))`);
    if (off.some((e) => !e.varde)) keep.push(`(${field} IS NOT NULL AND ${field} <> '')`);
    return keep.join(" AND ");
  };
  const names = setup.ordning.filter((name) => wanted.has(name) && !allHidden(name));
  const params = { LAYERS: names.join(","), STYLES: names.map((n) => (boundary.has(n) ? "" : `${n}_utan_text`)).join(",") };
  const filters = names.map(filterFor);
  // utan något släckt: inget filter alls (OpenLayers skickar inte parametrar som är undefined)
  params.CQL_FILTER = filters.some((f) => f !== "INCLUDE") ? filters.join(";") : undefined;
  return params;
}

// -- typsnitten -----------------------------------------------------------------------------------------------------
// Dokumentets typsnitt (plan.json, typsnitt) används om de finns på läsarens dator. Annars ett typsnitt med samma
// mått där det finns (Carlito för Calibri, Caladea för Cambria …), och sist ett vanligt typsnitt av samma slag.
const FONT_SUBSTITUTES = {
  "calibri": ["Carlito"], "calibri light": ["Calibri", "Carlito"], "cambria": ["Caladea"],
  "arial": ["Arimo", "Liberation Sans"], "times new roman": ["Tinos", "Liberation Serif"],
  "aptos display": ["Aptos"], "aptos": [], "georgia": ["Gelasio"], "segoe ui": [],
};
const SERIF = /times|cambria|georgia|garamond|book|serif|minion|palatino|baskerville|caslon|caladea/i;
function fontStack(name) {
  if (!name) return null;
  const clean = name.replace(/[^\p{L}\p{N} -]/gu, "");
  const generic = SERIF.test(clean) ? "Georgia, \"Times New Roman\", serif" : "\"Segoe UI\", system-ui, Roboto, Arial, sans-serif";
  const fonts = [clean, ...(FONT_SUBSTITUTES[clean.toLowerCase()] || [])].map((f) => `"${f}"`);
  return `${fonts.join(", ")}, ${generic}`;
}
function applyFonts(element, fonts = {}) {
  const set = (variable, name) => { const stack = fontStack(name); if (stack) element.style.setProperty(variable, stack); };
  set("--dokumenttypsnitt", fonts.text);
  set("--rubriktypsnitt", fonts.rubrik || fonts.text);
  set("--titeltypsnitt", fonts.titel || fonts.rubrik || fonts.text);
}
// Dokumentets formatering (plan.json, formatering): rubrikernas storlek och färg, radavstånd och avstånd efter stycke,
// som förhållanden till brödtexten. Det som saknas behåller webbkartans eget värde.
function applyFormatting(element, formatting = {}) {
  const set = (variable, value) => { if (value !== undefined && value !== null) element.style.setProperty(variable, String(value)); };
  set("--radavstand", formatting.radavstand);
  if (formatting.styckeavstand !== undefined) set("--styckeavstand", `${formatting.styckeavstand}em`);
  // Rubrik 1 är <h2> på webben (titeln är <h1>)
  for (const [level, heading] of Object.entries(formatting.rubriker || {})) {
    if (heading.storlek) set(`--rubrik${level}-storlek`, `${heading.storlek}em`);
    set(`--rubrik${level}-farg`, heading.farg);
  }
  const title = formatting.titel || {};
  if (title.storlek) set("--titel-storlek", `${title.storlek}em`);
  set("--titel-farg", title.farg);
}

// -- planhandlingen (webbtext) -------------------------------------------------------------------------------------
// Texten är pluginets egen HTML ur Word-dokumentet (rubriker, stycken, listor, tabeller, länkar och bilder; länkar bara
// till webbadresser). Avsnitten är dess <section id="op_…">.
async function loadText(url, container, { zoom = 1, fonts = {}, formatting = {} } = {}) {
  let html = window.RITA_DATA && window.RITA_DATA.text;
  if (typeof html !== "string") {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
    html = await response.text();
  }
  const article = document.createElement("article");
  article.className = "dokument";
  article.innerHTML = html;
  container.textContent = "";
  container.appendChild(article);
  // avsnitten, och vilken sida i Word-dokumentet de börjar på (sidbrytningarna står mellan blocken)
  const anchors = [];
  const breaks = [];
  let page = 1;
  for (const element of article.querySelectorAll(`section[id^="${PREFIX}"], .sidbrytning`)) {
    if (element.classList.contains("sidbrytning")) {
      page = Number(element.dataset.nasta) || page + 1; // sidnumret som i Word (förteckningens sidor visas inte)
      breaks.push(element);
    } else {
      anchors.push({ name: element.id, element, page });
    }
  }
  const box = container.parentElement; // textrutan som rullar
  const view = {
    // textens storlek i procent av standardstorleken
    get percent() { return Math.round(zoom * 100); },
    setZoom(value) {
      // läsningen stannar vid samma ställe i texten
      const at = box.scrollHeight ? box.scrollTop / box.scrollHeight : 0;
      zoom = value;
      container.style.setProperty("--textstorlek", String(zoom));
      box.scrollTop = at * box.scrollHeight;
    },
  };
  container.style.setProperty("--textstorlek", String(zoom));
  applyFonts(article, fonts);
  applyFormatting(article, formatting);
  return { anchors, view, breaks };
}

const escapeRegExp = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

// -- sidan --------------------------------------------------------------------------------------------------------
function legendSwatch(entry, svgs) {
  const canvas = document.createElement("canvas");
  const ratio = window.devicePixelRatio || 1;
  canvas.width = 30 * ratio;
  canvas.height = 18 * ratio;
  canvas.style.width = "30px";
  canvas.style.height = "18px";
  const context = ol.render.toContext(canvas.getContext("2d"), { size: [30, 18], pixelRatio: ratio });
  const geometry = entry.geometri === "yta" ? new ol.geom.Polygon([[[3, 3], [27, 3], [27, 15], [3, 15], [3, 3]]])
    : entry.geometri === "linje" ? new ol.geom.LineString([[2, 13], [28, 5]]) : new ol.geom.Point([15, 9]);
  for (const style of featureStyles(entry, geometry, { legend: true, svgs })) {
    context.setStyle(style);
    context.drawGeometry(geometry);
  }
  return canvas;
}

function describe(props) {
  const value = `${props.varde || "innehållstyp ej vald"}${props.status ? `, ${props.status}` : ""}`;
  return `${props.gruppnamn}: ${value}${props.namn ? ` (${props.namn})` : ""}`;
}

// -- inställningar som webbläsaren minns till nästa besök ---------------------------------------------------------
const STORE = "rita-webbkarta-";
function remembered(key, fallback) {
  try {
    const value = localStorage.getItem(STORE + key);
    return value === null ? fallback : JSON.parse(value);
  } catch {
    return fallback;
  }
}
function remember(key, value) {
  try { localStorage.setItem(STORE + key, JSON.stringify(value)); } catch { /* privat läge: glöms */ }
}

// -- innehållet som panel (mellanbred och smal skärm) -------------------------------------------------------------
const toc = () => document.getElementById("innehall");
function closeToc() {
  toc().classList.remove("oppen");
  document.getElementById("visa-innehall").setAttribute("aria-expanded", "false");
}
function setUpToc() {
  const button = document.getElementById("visa-innehall");
  button.addEventListener("click", () => {
    const open = toc().classList.toggle("oppen");
    button.setAttribute("aria-expanded", String(open));
  });
  document.addEventListener("pointerdown", (event) => {
    if (toc().classList.contains("oppen") && !toc().contains(event.target) && !button.contains(event.target)) closeToc();
  });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeToc(); });
}

// -- avdelaren: textens bredd i andel av utrymmet för text och karta ------------------------------------------------
// Från början får texten en bekväm radlängd (preferred, i pixlar), men mellan 40 och 60 % av utrymmet.
function setUpDivider(preferred) {
  const layout = document.querySelector(".sida");
  const divider = document.getElementById("delare");
  const panel = document.getElementById("lagerpanel");
  // lagerpanelen tar bara plats när den står i en egen kolumn (på mellanbred skärm ligger den över kartan)
  const panelWidth = () => (getComputedStyle(panel).gridColumnStart === "4" ? panel.offsetWidth : 0);
  const room = () => layout.clientWidth - toc().offsetWidth - divider.offsetWidth - panelWidth();
  let share = remembered("textandel", null);
  // Texten eller kartan kan fällas in helt ("text" eller "karta", annars null) med avdelaren själv: dra den nästan ända
  // ut till kanten. Från kanten dras den ut igen, eller fälls ut med ett klick på strecket.
  const handlers = { onFold: null };
  let fold = remembered("infalld", null);
  if (fold !== "text" && fold !== "karta") fold = null;
  function setFold(next, save = true) {
    const before = fold;
    fold = next;
    if (save) remember("infalld", fold);
    show();
    if (before !== fold && handlers.onFold) handlers.onFold(fold, before);
  }
  function show() {
    const wide = !NARROW.matches;
    layout.classList.toggle("text-infalld", wide && fold === "text");
    layout.classList.toggle("karta-infalld", wide && fold === "karta");
    if (wide) {
      const text = fold === "text" ? "Texten är infälld: klicka eller dra åt höger för att visa den igen"
        : fold === "karta" ? "Kartan är infälld: klicka eller dra åt vänster för att visa den igen"
          : "Dra för att ändra bredden mellan texten och kartan; dra ända ut till kanten för att fälla in texten eller kartan";
      divider.setAttribute("aria-label", text);
      divider.title = text;
    }
    apply();
  }
  function apply() {
    const space = room();
    if (space <= 0 || NARROW.matches) return; // på smal skärm styr listen kartans höjd i stället
    if (fold) {
      divider.setAttribute("aria-valuenow", fold === "text" ? "0" : "100");
      return;
    }
    const wanted = share === null ? Math.min(Math.max(preferred, space * 0.4), space * 0.6) : share * space;
    const width = Math.round(Math.min(Math.max(wanted, 280), space - 280));
    layout.style.setProperty("--textbredd", `${width}px`);
    divider.setAttribute("aria-valuenow", String(Math.round(100 * width / space)));
  }
  // nära kanten (mindre än halva minsta bredden kvar) fälls texten eller kartan in; annars mellan 20 och 80 %
  const EDGE = 140;
  function moveTo(x) {
    const space = room();
    const width = x - toc().getBoundingClientRect().right;
    if ((width < EDGE || space - width < EDGE) && downAt) share = downAt.share; // utfälld igen: bredden från före dragningen
    if (width < EDGE) return setFold("text", false);
    if (space - width < EDGE) return setFold("karta", false);
    share = Math.min(Math.max(width / space, 0.2), 0.8);
    if (fold) setFold(null, false);
    else apply();
  }
  let downAt = null; // var pekaren trycktes ned: ett klick utan att dra fäller ut det infällda
  divider.addEventListener("pointerdown", (event) => {
    downAt = { x: event.clientX, y: event.clientY, fold, share };
    divider.setPointerCapture(event.pointerId);
    divider.classList.add("drar");
    document.body.classList.add("drar");
  });
  divider.addEventListener("pointermove", (event) => {
    if (!NARROW.matches && divider.hasPointerCapture(event.pointerId)) moveTo(event.clientX);
  });
  const stop = () => {
    divider.classList.remove("drar");
    document.body.classList.remove("drar");
    if (NARROW.matches) return;
    if (share !== null) remember("textandel", share);
    remember("infalld", fold);
  };
  divider.addEventListener("pointerup", (event) => {
    const click = downAt && Math.hypot(event.clientX - downAt.x, event.clientY - downAt.y) < 4;
    if (click && !NARROW.matches && downAt.fold && fold === downAt.fold) setFold(null, false);
    downAt = null;
    stop();
  });
  divider.addEventListener("pointercancel", stop);
  divider.addEventListener("dblclick", () => { // tillbaka
    if (NARROW.matches) return;
    share = null;
    remember("textandel", null);
    if (fold) setFold(null);
    else apply();
  });
  divider.addEventListener("keydown", (event) => {
    const step = event.key === "ArrowLeft" ? -40 : event.key === "ArrowRight" ? 40 : 0;
    if (NARROW.matches || !step) return;
    event.preventDefault();
    // från infällt läge fäller piltangenten ut igen (åt rätt håll), annars flyttas avdelaren ett steg
    if (fold) {
      if ((fold === "text") === (step > 0)) setFold(null);
      return;
    }
    // ett steg till när texten eller kartan redan har sin minsta bredd fäller in den
    const width = (id) => document.getElementById(id).getBoundingClientRect().width;
    if (step < 0 && width("text") <= 281) setFold("text");
    else if (step > 0 && width("kartdel") <= 281) setFold("karta");
    else moveTo(divider.getBoundingClientRect().left + step);
    remember("textandel", share);
    remember("infalld", fold);
  });
  new ResizeObserver(apply).observe(layout);
  new ResizeObserver(apply).observe(panel); // lagerpanelen fälls ut eller ihop
  NARROW.addEventListener("change", show);
  show();
  setUpMobileDivider(layout, divider);
  return handlers;
}

// På smal skärm (mobil) ligger kartan över texten, och samma avdelare är en list emellan som dras upp och ned:
// kartans höjd i andel av sidans höjd (--karthojd), högst 75 %. Kartan blir aldrig lägre än att alla verktyg i den får
// plats (zoomknapparna, Hela planen, knappen Lager, skalstocken); dras listen längre upp fälls kartan ihop helt
// (andel 0), och den fälls ut igen när listen dras ned. Dubbelklick ger tillbaka standardhöjden.
const NARROW = window.matchMedia("(max-width: 900px)");
const MAP_SHARE = 0.35; // standardhöjden, som --karthojd i textkarta.css
const MAX_SHARE = 0.75;
// verktyg i kartan (webbkartans egna och Origos); de i kartans övre halva räknas uppifrån, de andra nedifrån (knappen
// Lager står nere i webbkartans egen karta och uppe i Origo och Hajk)
const MAP_TOOLS = ".ol-zoom, .o-zoom-in, .o-zoom-out, #hela-planen, #kartrubrik, #lager-knapp, .ol-attribution, "
  + ".o-tools-bottom, .ol-scale-line";
function setUpMobileDivider(layout, divider) {
  const mapPart = document.getElementById("kartdel");
  let share = remembered("karthojd", null);
  // den lägsta höjd där verktygen överst och nederst får plats utan att krocka (mätt från kartans kanter, så att det
  // gäller vilken höjd kartan än har)
  function smallest() {
    const area = mapPart.getBoundingClientRect();
    let top = 0;
    let bottom = 0;
    for (const tool of mapPart.querySelectorAll(MAP_TOOLS)) {
      const box = tool.getBoundingClientRect();
      if (!box.height) continue;
      if (box.top + box.height / 2 < area.top + area.height / 2) top = Math.max(top, box.bottom - area.top);
      else bottom = Math.max(bottom, area.bottom - box.top);
    }
    return Math.ceil(top + bottom + 8);
  }
  function apply() {
    if (NARROW.matches) {
      divider.setAttribute("aria-orientation", "horizontal");
      divider.setAttribute("aria-label", "Dra för att ändra höjden mellan kartan och texten");
      divider.removeAttribute("title");
      const room = layout.clientHeight;
      const closed = share === 0;
      layout.classList.toggle("karta-hopfalld", closed);
      const wanted = (share === null ? MAP_SHARE : share) * room;
      const height = closed ? 0 : Math.max(smallest(), Math.min(wanted, MAX_SHARE * room));
      layout.style.setProperty("--karthojd", `${Math.round(height)}px`);
      const map = mapPart.offsetHeight;
      divider.setAttribute("aria-valuenow", String(Math.round(100 * map / Math.max(layout.clientHeight, 1))));
    } else {
      divider.setAttribute("aria-orientation", "vertical"); // texten (aria-label) sätter setUpDivider
      layout.style.removeProperty("--karthojd");
      layout.classList.remove("karta-hopfalld");
    }
  }
  function moveTo(y) {
    const height = y - layout.getBoundingClientRect().top;
    const least = smallest();
    // under halva minsta höjden fälls kartan ihop; annars minst så hög att verktygen får plats
    share = height < least / 2 ? 0 : Math.min(Math.max(height, least), MAX_SHARE * layout.clientHeight) / layout.clientHeight;
    apply();
  }
  divider.addEventListener("pointermove", (event) => {
    if (NARROW.matches && divider.hasPointerCapture(event.pointerId)) moveTo(event.clientY);
  });
  const stop = () => { if (NARROW.matches && share !== null) remember("karthojd", share); };
  divider.addEventListener("pointerup", stop);
  divider.addEventListener("pointercancel", stop);
  divider.addEventListener("dblclick", () => {
    if (!NARROW.matches) return;
    share = null;
    remember("karthojd", null);
    apply();
  });
  divider.addEventListener("keydown", (event) => {
    const step = event.key === "ArrowUp" ? -30 : event.key === "ArrowDown" ? 30 : 0;
    if (!NARROW.matches || !step) return;
    event.preventDefault();
    moveTo(document.getElementById("kartdel").getBoundingClientRect().bottom + step);
    remember("karthojd", share);
  });
  NARROW.addEventListener("change", apply);
  new ResizeObserver(apply).observe(layout);
  apply();
}

// -- textens storlek -----------------------------------------------------------------------------------------------
const ZOOM_STEPS = [0.75, 0.85, 0.9, 1, 1.1, 1.25, 1.4, 1.6, 1.8, 2];
function setUpZoom(view) {
  const label = document.getElementById("forstoring-varde");
  if (!view) {
    document.querySelector(".forstoring").hidden = true;
    return;
  }
  function show() {
    label.textContent = `${view.percent}%`; // utan mellanslag: reglaget är smalt
    label.setAttribute("aria-label", `Textens storlek ${view.percent} procent`);
  }
  function set(value) {
    view.setZoom(value);
    remember("textstorlek", value);
    show();
  }
  function step(direction) {
    const now = view.percent / 100;
    const next = direction > 0 ? ZOOM_STEPS.find((z) => z > now + 0.01) : [...ZOOM_STEPS].reverse().find((z) => z < now - 0.01);
    if (next) set(next);
  }
  document.getElementById("mindre").addEventListener("click", () => step(-1));
  document.getElementById("storre").addEventListener("click", () => step(1));
  label.addEventListener("click", () => set(1)); // tillbaka till standardstorleken
  show();
}

// -- mjuk rullning med mushjulet ------------------------------------------------------------------------------------
// Ett hack på mushjulet flyttar texten en bit i taget i stället för ett ryck: texten glider mot målet och bromsar in.
// En pekplatta (små steg i pixlar) rullar redan mjukt och lämnas åt webbläsaren, liksom den som valt minskad rörelse.
function setUpSmoothWheel(box) {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  let target = null;
  let position = 0;
  let frame = null;
  const stop = () => {
    if (frame) cancelAnimationFrame(frame);
    frame = null;
    target = null;
  };
  function tick() {
    if (Math.abs(box.scrollTop - Math.round(position)) > 2) return stop(); // någon annan rullade (rullningslisten)
    const left = target - position;
    position = Math.abs(left) < 0.5 ? target : position + left * 0.16;
    box.scrollTop = position;
    if (position === target) return stop();
    frame = requestAnimationFrame(tick);
  }
  box.addEventListener("wheel", (event) => {
    if (event.ctrlKey || Math.abs(event.deltaX) > Math.abs(event.deltaY)) return;
    if (event.deltaMode === 0 && Math.abs(event.deltaY) < 50 && target === null) return; // pekplatta
    event.preventDefault();
    const step = event.deltaMode === 1 ? event.deltaY * 40
      : event.deltaMode === 2 ? event.deltaY * box.clientHeight : event.deltaY;
    if (target === null) position = box.scrollTop;
    const max = box.scrollHeight - box.clientHeight;
    target = Math.max(0, Math.min(max, (target ?? box.scrollTop) + step));
    if (!frame) frame = requestAnimationFrame(tick);
  }, { passive: false });
  for (const type of ["pointerdown", "keydown", "touchstart"]) box.addEventListener(type, stop, { passive: true });
  return { stop };
}

// Sidnumret och textens storlek tonas bort när man inte rullar i texten, så att de inte ligger över texten man läser.
const QUIET_AFTER = 1500; // millisekunder efter den senaste rullningen
function setUpQuietTools(box) {
  const tools = box.querySelector(".textverktyg");
  if (!tools) return;
  let timer = null;
  const rest = () => tools.classList.add("vilar");
  box.addEventListener("scroll", () => {
    tools.classList.remove("vilar");
    clearTimeout(timer);
    timer = setTimeout(rest, QUIET_AFTER);
  }, { passive: true });
  timer = setTimeout(rest, QUIET_AFTER); // syns en stund när sidan öppnas, så att man ser att de finns
}

// -- lagerpanelen fälls ut och ihop ---------------------------------------------------------------------------------
// Knappen Lager i kartan fäller ut panelen mellan texten och kartan (på smal skärm glider den fram över sidan).
// Från början infälld, så att den inte tar plats; webbläsaren minns läsarens eget val.
function setUpLayerPanel(map) {
  const button = document.getElementById("lager-knapp");
  const panel = document.getElementById("lagerpanel");
  const layout = document.querySelector(".sida");
  function set(open) {
    panel.hidden = !open;
    layout.classList.toggle("lager-oppen", open);
    button.setAttribute("aria-expanded", String(open));
    remember("lagerpanel", open);
    // kartan blir smalare eller bredare
    requestAnimationFrame(() => map.updateSize());
  }
  // på smal skärm ligger panelen över sidan: den är alltid infälld när sidan öppnas, och fälls ihop vid klick utanför
  set(remembered("lagerpanel", false) && !NARROW.matches);
  document.addEventListener("pointerdown", (event) => {
    if (NARROW.matches && !panel.hidden && !panel.contains(event.target) && !button.contains(event.target)) {
      panel.hidden = true;
      layout.classList.remove("lager-oppen");
      button.setAttribute("aria-expanded", "false");
    }
  });
  button.addEventListener("click", () => {
    const open = panel.hidden;
    set(open);
    if (open) document.getElementById("lagerlista").focus();
  });
  document.getElementById("stang-lager").addEventListener("click", () => { set(false); button.focus(); });
  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape") { set(false); button.focus(); }
  });
}

// Webbkartans egen karta: OpenStreetMap under planens symboler.
// OpenStreetMaps kartbilder kräver att sidan har en webbadress (deras regler: utan avsändare blir bilderna "Access
// blocked"). Öppnad direkt från disken visas planen därför utan bakgrundskarta.
const FROM_DISK = location.protocol === "file:";

function ownMap() {
  // Kartan går att flytta och zooma med tangentbordet (pilarna, + och −) när den har fokus: den får en tabbstopp och
  // en beskrivning. Allt kartan visar står också i texten, som är sidans huvudsak.
  const target = document.getElementById("karta");
  target.tabIndex = 0;
  target.setAttribute("role", "region");
  target.setAttribute("aria-label", "Karta över planen. Flytta med piltangenterna, zooma med plus och minus.");
  const map = new ol.Map({
    target,
    keyboardEventTarget: target,
    layers: FROM_DISK ? [] : [new ol.layer.Tile({ source: new ol.source.OSM(), className: "bakgrund" })],
    view: new ol.View({ maxZoom: MAX_ZOOM + 2, minZoom: 5 }),
    controls: ol.control.defaults.defaults({ rotate: false }).extend([new ol.control.ScaleLine()]),
  });
  return { map };
}

// -- planen ändrad efter exporten ---------------------------------------------------------------------------------
// I Origo och Hajk ritar GeoServer planen som den är i databasen nu, medan texten, markeringarna och
// lagerlistan är från exporten. Sidans inställningar har planen som den var vid exporten (``kontroll``: antalet
// objekt och den senaste ändringen, versiongiltigfran, per lager); GeoServer frågas genom WFS. Har planen ändrats
// visas en upplysning överst. Svarar inte GeoServer (WFS avstängt, ett lager saknas) visas ingenting.
const ONLY_SECONDS = (value) => String(value).replace(/(\.\d+)?(Z|[+-]\d\d:?\d\d)?$/, "").slice(0, 19);

async function checkChanged(check) {
  if (!check || !check.wfs || !check.lager) return [];
  const changed = [];
  await Promise.all(Object.entries(check.lager).map(async ([name, then]) => {
    const params = new URLSearchParams({ service: "WFS", version: "2.0.0", request: "GetFeature", typeNames: name,
      outputFormat: "application/json", count: "1", sortBy: "versiongiltigfran DESC",
      propertyName: "versiongiltigfran" });
    try {
      const answer = await fetch(`${check.wfs}?${params}`, { cache: "no-cache" });
      if (!answer.ok) return;
      const now = await answer.json();
      const count = typeof now.numberMatched === "number" ? now.numberMatched : now.totalFeatures;
      const first = (now.features || [])[0];
      const latest = first && first.properties ? first.properties.versiongiltigfran : null;
      const moreOrFewer = typeof count === "number" && typeof then.antal === "number" && count !== then.antal;
      const later = latest && then.senast && ONLY_SECONDS(latest) > ONLY_SECONDS(then.senast);
      if (moreOrFewer || later) changed.push(name);
    } catch (error) {
      console.warn(`Kunde inte jämföra ${name} med GeoServer: ${error.message}`);
    }
  }));
  if (changed.length) showChanged(check.exporterad);
  return changed;
}

function showChanged(exported) {
  if (document.getElementById("planen-andrad")) return;
  const when = exported ? new Date(exported) : null;
  const date = when && !Number.isNaN(when.getTime())
    ? ` (${when.toLocaleDateString("sv-SE", { day: "numeric", month: "long", year: "numeric" })})` : "";
  const notice = document.createElement("div");
  notice.id = "planen-andrad";
  notice.setAttribute("role", "status");
  const text = document.createElement("p");
  text.textContent = `Planen har ändrats efter att webbkartan gjordes${date}. Kartan visar planen som den är nu, men `
    + "texten, markeringarna och lagerlistan är från när webbkartan gjordes.";
  const close = document.createElement("button");
  close.type = "button";
  close.textContent = "Stäng";
  close.addEventListener("click", () => notice.remove());
  notice.append(text, close);
  document.querySelector(".topp").after(notice);
}

// -- sökning ------------------------------------------------------------------------------------------------------
// Sökrutan högst upp i innehållsförteckningen. Medan man skriver visas förslag i stället för förteckningen: först
// rubrikerna som innehåller ordet, sedan stycken i löptexten med en bit av texten runt träffen. Förslagen väljs med
// klick eller piltangenterna och Enter; Esc tömmer rutan och visar förteckningen igen. Ett valt stycke visas i texten
// med träffarna markerade, och kartan visar avsnittet det står i.
const SEARCH_MIN = 2; // så många tecken innan förslagen visas
const SEARCH_MAX_TEXT = 60; // högst så många stycken i listan
const TEXT_BLOCKS = "p, li, td, th, figcaption, caption";
const lower = (text) => text.toLocaleLowerCase("sv");

function snippet(text, at, length, before = 40, after = 90) {
  const start = Math.max(0, at - before);
  const end = Math.min(text.length, at + length + after);
  // börja och sluta helst mellan ord
  const space = text.indexOf(" ", start);
  const from = start > 0 && space >= 0 && space < at ? space + 1 : start;
  const last = text.lastIndexOf(" ", end);
  const to = end < text.length && last >= at + length ? last : end;
  return { text: text.slice(from, to), cut: [from > 0, to < text.length] };
}

// Texten med det sökta markerat, som DOM-noder (aldrig innerHTML: texten kommer ur dokumentet).
function highlighted(text, query, { cut = [false, false] } = {}) {
  const fragment = document.createDocumentFragment();
  if (cut[0]) fragment.append("… ");
  const haystack = lower(text);
  let at = 0;
  for (let found = haystack.indexOf(query); found >= 0; found = haystack.indexOf(query, at)) {
    fragment.append(text.slice(at, found));
    fragment.append(Object.assign(document.createElement("mark"), { textContent: text.slice(found, found + query.length) }));
    at = found + query.length;
  }
  fragment.append(text.slice(at));
  if (cut[1]) fragment.append(" …");
  return fragment;
}

// Markerar träffarna i ett stycke i texten (bara inom en textnod) och tar bort förra markeringen.
function markInText(block, query) {
  for (const old of document.querySelectorAll("mark.soktraff")) {
    const parent = old.parentNode;
    old.replaceWith(document.createTextNode(old.textContent));
    parent.normalize();
  }
  if (!block) return;
  const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  for (const node of nodes) {
    const text = node.nodeValue;
    const haystack = lower(text);
    if (!haystack.includes(query)) continue;
    const fragment = document.createDocumentFragment();
    let at = 0;
    for (let found = haystack.indexOf(query); found >= 0; found = haystack.indexOf(query, at)) {
      fragment.append(text.slice(at, found));
      fragment.append(Object.assign(document.createElement("mark"),
        { className: "soktraff", textContent: text.slice(found, found + query.length) }));
      at = found + query.length;
    }
    fragment.append(text.slice(at));
    node.replaceWith(fragment);
  }
}

function setUpSearch({ anchors, sectionsByName, pages, goTo, showBlock }) {
  const input = document.getElementById("sokruta");
  const results = document.getElementById("sokresultat");
  const list = document.getElementById("avsnittslista");
  if (!input || !results) return;
  // styckena i löptexten (inte stycken inne i andra, som ett stycke i en punkt eller tabellruta)
  const blocks = [...pages.querySelectorAll(TEXT_BLOCKS)].filter((b) => !b.querySelector(TEXT_BLOCKS)
    && !b.closest("h1, h2, h3, h4, h5, h6"));
  const sectionOf = (block) => {
    const element = block.closest(`section[id^="${PREFIX}"]`);
    return element ? sectionsByName.get(element.id) : null;
  };
  let options = []; // [{ element, choose }]
  let active = -1;
  let query = "";

  function setActive(index) {
    active = index;
    options.forEach((option, i) => option.element.setAttribute("aria-selected", String(i === index)));
    if (index >= 0) {
      input.setAttribute("aria-activedescendant", options[index].element.id);
      options[index].element.scrollIntoView({ block: "nearest" });
    } else {
      input.removeAttribute("aria-activedescendant");
    }
  }

  function addOption(content, choose, className) {
    const element = document.createElement("div");
    element.id = `sokforslag-${options.length}`;
    element.className = `forslag ${className}`;
    element.setAttribute("role", "option");
    element.setAttribute("aria-selected", "false");
    element.append(content);
    element.addEventListener("mousedown", (event) => event.preventDefault()); // rutan behåller fokus
    const index = options.length;
    element.addEventListener("click", () => { setActive(index); choose(); });
    options.push({ element, choose });
    return element;
  }

  function group(title, count) {
    const heading = document.createElement("div");
    heading.className = "forslagsgrupp";
    heading.setAttribute("role", "presentation");
    heading.textContent = `${title} (${count})`;
    return heading;
  }

  function search() {
    query = lower(input.value.trim());
    results.textContent = "";
    options = [];
    active = -1;
    input.removeAttribute("aria-activedescendant");
    const searching = query.length >= SEARCH_MIN;
    results.hidden = !searching;
    list.hidden = searching;
    input.setAttribute("aria-expanded", String(searching));
    if (!searching) {
      markInText(null, query);
      return;
    }
    // 1. rubriker
    const headings = anchors.map((a) => sectionsByName.get(a.name)).filter((s) => s && lower(s.rubrik || "").includes(query));
    if (headings.length) {
      results.append(group("Rubriker", headings.length));
      for (const section of headings) {
        const content = highlighted(section.rubrik, query);
        results.append(addOption(content, () => { markInText(null, query); goTo(section.bokmarke); }, "rubrik"));
      }
    }
    // 2. löptext
    const hits = [];
    for (const block of blocks) {
      const text = block.textContent.replace(/\s+/g, " ").trim();
      const at = lower(text).indexOf(query);
      if (at >= 0) hits.push({ block, text, at });
    }
    if (hits.length) {
      results.append(group("I texten", hits.length));
      for (const hit of hits.slice(0, SEARCH_MAX_TEXT)) {
        const content = document.createDocumentFragment();
        const section = sectionOf(hit.block);
        if (section && section.rubrik) {
          content.append(Object.assign(document.createElement("span"), { className: "avsnitt", textContent: section.rubrik }));
        }
        const part = snippet(hit.text, hit.at, query.length);
        const line = document.createElement("span");
        line.className = "utdrag";
        line.append(highlighted(part.text, query, { cut: part.cut }));
        content.append(line);
        results.append(addOption(content, () => { markInText(hit.block, query); showBlock(hit.block); }, "stycke"));
      }
      if (hits.length > SEARCH_MAX_TEXT) {
        const more = document.createElement("p");
        more.className = "fler";
        more.textContent = `Visar de första ${SEARCH_MAX_TEXT}. Skriv fler ord för att hitta rätt.`;
        results.append(more);
      }
    }
    if (!options.length) {
      const none = document.createElement("p");
      none.className = "fler";
      none.textContent = `Inget i planen innehåller ”${input.value.trim()}”.`;
      results.append(none);
    }
  }

  let timer = null;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(search, 120);
  });
  input.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      if (!options.length) return;
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActive((active + step + options.length) % options.length);
    } else if (event.key === "Enter") {
      clearTimeout(timer);
      if (lower(input.value.trim()) !== query) search();
      if (options.length) options[Math.max(active, 0)].choose();
      event.preventDefault();
    } else if (event.key === "Escape") {
      input.value = "";
      search();
    }
  });
  // webbläsarens eget kryss i sökrutan
  input.addEventListener("search", () => { if (!input.value) search(); });
}

// -- utseende: egen rubrik, logotyp och färger (plan.json "utseende", valda i pluginets dialog Webbkarta) ------------
function hexRgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function rgbHex(rgb) {
  return "#" + rgb.map((v) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, "0")).join("");
}
// relativ luminans och kontrast enligt WCAG 2
function luminance(hex) {
  const [r, g, b] = hexRgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function contrast(a, b) {
  const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}
function mix(hex, other, share) {
  const a = hexRgb(hex), b = hexRgb(other);
  return rgbHex(a.map((v, i) => v * share + b[i] * (1 - share)));
}
// samma färgton, mörkare tills den har kontrasten mot alla bakgrunderna
function darkEnough(hex, backgrounds, needed) {
  for (let step = 0; step <= 20; step++) {
    const candidate = mix(hex, "#000000", 1 - step * 0.05);
    if (backgrounds.every((bg) => contrast(candidate, bg) >= needed)) return candidate;
  }
  return "#000000";
}
const HEX_COLOR = /^#[0-9a-f]{6}$/i;
function applyAppearance(look) {
  if (!look) return;
  const root = document.documentElement.style;
  if (look.rubrik) {
    document.title = look.rubrik;
    document.getElementById("titel").textContent = look.rubrik;
  }
  if (look.logotyp) {
    const logo = document.getElementById("logotyp");
    logo.src = look.logotyp;
    logo.hidden = false;
    logo.addEventListener("error", () => { logo.hidden = true; });
  }
  if (Number.isFinite(look.hojd) && look.hojd >= 32 && look.hojd <= 160) {
    root.setProperty("--topp-hojd", `${look.hojd}px`);
  }
  if (HEX_COLOR.test(look.topp || "")) {
    root.setProperty("--topp-bakgrund", look.topp);
    // vit eller mörk text, den som syns bäst mot fältet
    root.setProperty("--topp-text", contrast("#ffffff", look.topp) >= contrast("#16181a", look.topp) ? "#fff" : "#16181a");
  }
  if (HEX_COLOR.test(look.text || "")) root.setProperty("--topp-text", look.text); // en egen färg på rubriken
  if (Number.isFinite(look.logostorlek) && look.logostorlek >= 16 && look.logostorlek <= 150) {
    root.setProperty("--logostorlek", `${look.logostorlek}px`); // aldrig högre än fältet
  }
  if (Number.isFinite(look.rubrikstorlek) && look.rubrikstorlek >= 12 && look.rubrikstorlek <= 48) {
    root.setProperty("--topp-rubrikstorlek", `${look.rubrikstorlek}px`);
  }
  // rubrikens typsnitt: ett namn (finns det inte hos läsaren blir det systemets) eller en fil som följer med
  const font = look.typsnitt;
  if (font && /^[\p{L}\p{N} ._-]{1,60}$/u.test(font.namn || "")) {
    const fallback = 'system-ui, "Segoe UI", Roboto, Arial, sans-serif';
    if (font.fil && /^rubriktypsnitt\.(woff2|woff|ttf|otf)$/.test(font.fil) && window.FontFace) {
      const face = new FontFace("Rita rubrik", `url("${font.fil}")`);
      document.fonts.add(face);
      face.load().catch(() => {}); // går filen inte att läsa blir det systemets typsnitt
      root.setProperty("--topp-typsnitt", `"Rita rubrik", "${font.namn}", ${fallback}`);
    } else {
      root.setProperty("--topp-typsnitt", `"${font.namn}", ${fallback}`);
    }
  }
  if (HEX_COLOR.test(look.accent || "")) {
    const light = mix(look.accent, "#ffffff", 0.13);
    highlight = look.accent;
    root.setProperty("--gummiband", look.accent);
    root.setProperty("--accent-ljus", light);
    root.setProperty("--accent-mork", darkEnough(look.accent, ["#ffffff", light], 4.5));
    root.setProperty("--fokus", darkEnough(look.accent, ["#ffffff", "#f1f1ee"], 3));
  }
}

async function start({ createMap = ownMap } = {}) {
  const data = window.RITA_DATA && window.RITA_DATA.plan ? window.RITA_DATA.plan : await loadPlan();
  document.title = data.titel;
  document.getElementById("titel").textContent = data.titel;
  document.getElementById("kommun").textContent = data.kommun;
  applyAppearance(data.utseende);
  const sectionsByName = new Map(data.avsnitt.map((s) => [s.bokmarke, s]));

  const { map, ...mapOptions } = await createMap(data);
  const info = document.getElementById("info");
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !info.hidden) info.hidden = true;
  });
  const textMap = createTextMap(map, data, { onChoose: showInfo, ...mapOptions });
  map.getView().fit(textMap.fullExtent, { padding: [60, 40, 60, 40] });

  const textBox = document.getElementById("text");
  const divider = setUpDivider(46 * 16 + 48); // ungefär 75 tecken per rad
  const pages = document.getElementById("sidor");
  let anchors = [];
  let view = null;
  let breaks = [];
  try {
    ({ anchors, view, breaks } = await loadText(data.text, pages, { zoom: remembered("textstorlek", 1), fonts: data.typsnitt || {},
      formatting: data.formatering || {} }));
  } catch (error) {
    pages.innerHTML = "";
    const p = document.createElement("p");
    p.className = "laddar";
    p.textContent = `Planhandlingen kunde inte visas (${error.message}).`;
    pages.appendChild(p);
  }
  // var avsnittet börjar i textrutan (från textens början)
  const position = (anchor) => anchor.element.getBoundingClientRect().top - textBox.getBoundingClientRect().top
    + textBox.scrollTop;

  // innehållsförteckningen: avsnitten i läsordning, med rubriken ur planen
  const list = document.getElementById("avsnittslista");
  const buttons = new Map();
  const top = Math.min(...anchors.map((a) => (sectionsByName.get(a.name) || {}).niva || 1));
  // Kapitlen (översta rubriknivån) är utfällda; pilen framför ett kapitel fäller ihop eller ut det.
  // Kapitlet man läser markeras.
  const items = new Map(); // bokmärke -> li
  const chapterOf = new Map(); // bokmärke -> kapitlets bokmärke
  const folded = new Map(); // kapitlets bokmärke -> "open" | "closed" (valt med pilen)
  let chapter = null;
  let activeChapter = null;
  function refreshTree() {
    for (const [name, item] of items) {
      const own = chapterOf.get(name);
      if (own === name) {
        const open = folded.get(name) !== "closed";
        item.classList.toggle("oppen", open);
        item.classList.toggle("aktivt-kapitel", name === activeChapter);
        const toggle = item.querySelector(".fall");
        if (toggle) toggle.setAttribute("aria-expanded", String(open));
      } else if (own) {
        item.classList.toggle("dold", !items.get(own).classList.contains("oppen"));
      }
    }
  }
  for (const anchor of anchors) {
    const section = sectionsByName.get(anchor.name) || { bokmarke: anchor.name, rubrik: "", objekt: [] };
    sectionsByName.set(anchor.name, section);
    const item = document.createElement("li");
    const level = Math.min(4, Math.max(1, (section.niva || 1) - top + 1));
    item.className = `niva-${level}`;
    if (level === 1) chapter = anchor.name;
    if (chapter) chapterOf.set(anchor.name, chapter);
    items.set(anchor.name, item);
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = section.rubrik || "Avsnitt utan rubrik";
    button.title = section.rubrik || "";
    if (section.objekt.length) {
      const mark = document.createElement("span");
      mark.className = "karttecken"; // röd prick: avsnittet har innehåll i kartan
      mark.title = "Visas i kartan";
      mark.setAttribute("role", "img");
      mark.setAttribute("aria-label", "Visas i kartan");
      button.appendChild(mark);
    }
    button.addEventListener("click", () => goTo(anchor.name));
    item.appendChild(button);
    list.appendChild(item);
    buttons.set(anchor.name, button);
  }
  for (const [name, own] of chapterOf) {
    if (own === name || items.get(own).classList.contains("kapitel")) continue;
    const head = items.get(own);
    head.classList.add("kapitel");
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "fall";
    toggle.setAttribute("aria-label", `Visa eller dölj underrubrikerna i ${sectionsByName.get(own).rubrik || "kapitlet"}`);
    toggle.addEventListener("click", () => {
      folded.set(own, head.classList.contains("oppen") ? "closed" : "open");
      refreshTree();
    });
    head.prepend(toggle);
  }
  refreshTree();

  // hur långt man har läst, som en tunn linje under rubriken Innehåll
  const progress = document.getElementById("lasframsteg");
  function showProgress() {
    const total = textBox.scrollHeight - textBox.clientHeight;
    const share = total > 0 ? Math.min(100, Math.round(100 * textBox.scrollTop / total)) : 0;
    progress.firstElementChild.style.width = `${share}%`;
    progress.setAttribute("aria-valuenow", String(share));
  }
  textBox.addEventListener("scroll", showProgress, { passive: true });
  showProgress();

  // vilken sida i dokumentet man läser (vid läslinjen), som i Word
  const pageLabel = document.getElementById("sida-nu");
  const end = pages.querySelector(".sidslut");
  const totalPages = Number(end && end.dataset.sida) || breaks.length + 1;
  function showPage() {
    if (!breaks.length) return;
    const line = textBox.scrollTop + textBox.clientHeight * READING_LINE;
    const top = textBox.getBoundingClientRect().top - textBox.scrollTop;
    const passed = breaks.filter((b) => b.getBoundingClientRect().top - top <= line);
    const last = passed[passed.length - 1];
    const page = last ? Number(last.dataset.nasta) || passed.length + 1 : 1;
    // smalt reglage: sidan som ett bråk, 1 över 42; skärmläsare får hela meningen
    pageLabel.replaceChildren(String(page), Object.assign(document.createElement("small"), { textContent: String(totalPages) }));
    pageLabel.setAttribute("aria-label", `Sida ${page} av ${totalPages}`);
    pageLabel.title = `Sida ${page} av ${totalPages}`;
  }
  if (breaks.length) {
    pageLabel.hidden = false;
    textBox.addEventListener("scroll", showPage, { passive: true });
    new ResizeObserver(showPage).observe(textBox);
    showPage();
  }
  if (!anchors.length && data.avsnitt.length) {
    const note = document.createElement("li");
    note.textContent = "Planhandlingen saknar bokmärken (op_…).";
    list.appendChild(note);
  }

  // Ett avsnitt som väljs i innehållsförteckningen eller kartan gäller tills man själv bläddrar: ett kort avsnitt
  // kan annars inte komma ned till läslinjen, och avsnittet under skulle visas i stället.
  let chosen = null;
  function goTo(name) {
    const anchor = anchors.find((a) => a.name === name);
    if (anchor) {
      chosen = name;
      if (wheel) wheel.stop(); // mushjulets glidning får inte dra emot
      textBox.scrollTo({ top: position(anchor) - 16, behavior: smooth() });
      update();
      // fokus till avsnittets rubrik, så att tangentbord och skärmläsare fortsätter i texten, inte i förteckningen
      const heading = anchor.element.matches("h1, h2, h3, h4, h5, h6") ? anchor.element
        : anchor.element.querySelector("h1, h2, h3, h4, h5, h6") || anchor.element;
      if (!heading.hasAttribute("tabindex")) heading.setAttribute("tabindex", "-1");
      heading.focus({ preventScroll: true });
    }
    closeToc();
  }
  for (const type of ["wheel", "touchstart", "keydown", "pointerdown"]) {
    textBox.addEventListener(type, () => { chosen = null; }, { passive: true });
  }

  // Ett klick i texten visar avsnittet som man klickade i (rubriken närmast ovanför), som ett klick i
  // innehållsförteckningen men utan att texten flyttas. Den som markerar text för att kopiera den påverkar inget.
  pages.addEventListener("click", (event) => {
    if (String(window.getSelection() || "").trim() || event.target.closest("a, .namnlank")) return;
    const y = event.clientY - textBox.getBoundingClientRect().top + textBox.scrollTop;
    let hit = null;
    for (const anchor of anchors) {
      if (position(anchor) <= y + 4) hit = anchor;
      else break;
    }
    if (!hit) return;
    chosen = hit.name;
    update();
  });

  // Namnen på planens objekt i texten (till exempel "Norrby") går att klicka på, men bara i avsnitt som är kopplade
  // till objektet (bokmärket säger vad avsnittet handlar om): en ort som nämns i förbigående i kapitlet om
  // riksintressen ska inte byta temakarta. Kartan visar objekten med namnet i avsnittets tema.
  const named = new Map();
  for (const feature of data.objekt.features) {
    const name = (feature.properties.namn || "").trim();
    if (name.length < 3 || feature.properties.grupp === "plangeometri") continue; // planens namn står överallt
    if (!named.has(name)) named.set(name, []);
    named.get(name).push(feature.properties.id);
  }
  const names = [...named.keys()].sort((a, b) => b.length - a.length); // längsta namnet först
  const pattern = names.length
    ? new RegExp("(^|[^\\p{L}\\p{N}])(" + names.map(escapeRegExp).join("|") + ")(?=$|[^\\p{L}\\p{N}])", "giu")
    : null;
  function chooseName(name, sectionName) {
    const section = sectionsByName.get(sectionName) || { objekt: [] };
    const linked = new Set(section.objekt);
    const ids = named.get(name).filter((id) => linked.has(id));
    const own = themeFor(section);
    const key = `namn:${name}:${sectionName}`;
    sectionsByName.set(key, { bokmarke: key, rubrik: name, objekt: ids, namn: true,
      tema: textMap.themeOf(ids, [own, ...themes.map((t) => t.grupp)]) || own });
    chosen = key;
    update();
  }
  // Namnen blir knappar i själva texten (inte i rubriker, länkar eller tabellhuvuden).
  function markNames(root) {
    if (!pattern) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: (node) => (node.parentElement.closest("h1, h2, h3, h4, h5, h6, a, button, th")
        ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const sectionElement = node.parentElement.closest(`section[id^="${PREFIX}"]`);
      const section = sectionElement && sectionsByName.get(sectionElement.id);
      if (!section || !section.objekt.length) continue;
      const linked = new Set(section.objekt);
      const text = node.nodeValue;
      pattern.lastIndex = 0;
      const matches = [...text.matchAll(pattern)];
      if (!matches.length) continue;
      const fragment = document.createDocumentFragment();
      let at = 0;
      for (const match of matches) {
        const found = names.find((n) => n.toLowerCase() === match[2].toLowerCase());
        const start = match.index + match[1].length;
        if (!found || start < at || !named.get(found).some((id) => linked.has(id))) continue;
        fragment.appendChild(document.createTextNode(text.slice(at, start)));
        const link = document.createElement("button");
        link.type = "button";
        link.className = "namnlank";
        link.textContent = match[2];
        link.title = `Visa ${found} i kartan`;
        link.addEventListener("click", (event) => { event.stopPropagation(); chooseName(found, sectionElement.id); });
        fragment.appendChild(link);
        at = start + match[2].length;
      }
      fragment.appendChild(document.createTextNode(text.slice(at)));
      node.replaceWith(fragment);
    }
  }
  markNames(pages);

  // Temakartorna: en per kategori i ÖP-katalogen som planen har innehåll i, i teckenförklaringens ordning.
  const themes = [];
  for (const entry of data.teckenforklaring) {
    if (entry.grupp !== BOUNDARY && !themes.some((t) => t.grupp === entry.grupp)) {
      themes.push({ grupp: entry.grupp, namn: entry.gruppnamn });
    }
  }
  const fallbackTheme = (themes.find((t) => t.grupp === DEFAULT_THEME) || themes[0] || {}).grupp || null;

  // Temat som en rubrik heter som, till exempel "Klimatrelaterade risker" eller "Riksintressen".
  function themeNamed(text) {
    const heading = normalize(text);
    return (heading && themes.find((t) => [t.namn, ...(THEME_HEADINGS[t.grupp] || [])].map(normalize)
      .some((name) => heading === name || heading.startsWith(`${name} `)))) || null;
  }

  // Kapitlets tema: närmaste rubrik ovanför (eller avsnittet självt) som heter som en kategori, till exempel
  // "Mark- och vattenanvändning" eller "Klimatrelaterade risker".
  function chapterTheme(name) {
    const index = anchors.findIndex((a) => a.name === name);
    let limit = Infinity;
    for (let i = index; i >= 0; i--) {
      const section = sectionsByName.get(anchors[i].name) || {};
      const level = section.niva || 1;
      if (i !== index && level >= limit) continue;
      limit = level;
      const theme = themeNamed(section.rubrik);
      if (theme) return theme.grupp;
      if (level <= 1) break;
    }
    return null;
  }
  // Ett avsnitt som gäller hela planen (inga kopplade objekt, inget kapitel med tema) visar bara planens gräns.
  // Utan teman i planen (null) visas allt.
  const wholePlan = themes.length ? BOUNDARY : null;
  function themeFor(section) {
    if (!section) return wholePlan;
    if (section.tema !== undefined) return section.tema; // ett namn i texten: avsnittets tema
    const chapter = chapterTheme(section.bokmarke);
    // Område (orternas namn) sist: en ort som också är en nod i utvecklingsinriktningen visar den
    const order = [chapter, fallbackTheme, ...themes.map((t) => t.grupp).filter((g) => g !== "omrade"), "omrade"];
    return textMap.themeOf(section.objekt || [], order) || (section.namn ? null : chapter) || wholePlan;
  }

  let current;
  function update() {
    let name = chosen;
    if (!name) {
      const line = textBox.scrollTop + textBox.clientHeight * READING_LINE;
      let active = null;
      for (const anchor of anchors) {
        if (position(anchor) <= line) active = anchor;
        else break;
      }
      name = active ? active.name : null;
    }
    if (name === current) return;
    current = name;
    buttons.forEach((button, key) => button.setAttribute("aria-current", String(key === name)));
    items.forEach((item, key) => item.classList.toggle("last", key === name));
    anchors.forEach((anchor) => anchor.element.classList.toggle("last", anchor.name === name));
    if (name && chapterOf.has(name) && chapterOf.get(name) !== activeChapter) {
      activeChapter = chapterOf.get(name);
      refreshTree();
      // innehållsförteckningen följer med utan att något annat på sidan rör sig (scrollIntoView kan flytta allt)
      const nav = toc();
      const button = buttons.get(name);
      const top = button.getBoundingClientRect().top - nav.getBoundingClientRect().top;
      if (top < 40 || top > nav.clientHeight - 40) {
        nav.scrollTo({ top: nav.scrollTop + top - nav.clientHeight / 3, behavior: smooth() });
      }
    }
    const section = name ? sectionsByName.get(name) : null;
    // en rubrik som heter som ett tema (kapitlet Mark- och vattenanvändning) visar hela temat i hela planen
    // likaså ett avsnitt som är kopplat till hela temat (kryssat på temat i Skapa bokmärken i planhandling)
    const wholeTheme = section && !section.namn ? textMap.wholeThemeOf(section.objekt || []) : null;
    const themeHeading = section && !section.namn
      ? themeNamed(section.rubrik) || (wholeTheme && { grupp: wholeTheme }) : null;
    const theme = themeHeading ? themeHeading.grupp : themeFor(section);
    document.getElementById("kartans-tema").textContent = theme === BOUNDARY ? "Planområdet"
      : (themes.find((t) => t.grupp === theme) || {}).namn || "";
    const shown = textMap.show(section && section.objekt.length && !themeHeading ? section : null, theme) || [];
    const heading = section ? (section.rubrik || "Avsnitt utan rubrik") : "Hela planen";
    document.getElementById("kartan-visar").textContent = themeHeading
      ? "Kartan visar hela temat"
      : section && section.namn
      ? `Kartan visar: ${heading} (namnet i texten)`
      : shown.length
      ? `Kartan visar: ${heading} (${shown.length} objekt)`
      : section && section.objekt.length
      ? `${heading} har inget innehåll i den här temakartan`
      : section && theme && theme !== BOUNDARY
      ? "Kartan visar hela temat" // ett avsnitt i kapitlet som inte är kopplat till något
      : `Kartan visar hela planen${section ? ` – ${heading} gäller inte ett visst område` : ""}`;
    drawLayers();
  }

  // Lagerpanelen: alla planens lager (teckenförklaringens rader) i grupper per tema, med symbolen, så att den också
  // är kartans teckenförklaring. Vyn är det som avsnittet man läser visar (temat); läsaren kan tända och släcka vad
  // som helst ovanpå det, och det gäller i alla avsnitt tills läsaren återställer till vyn. Temat i vyn är
  // utfällt; de andra grupperna fälls ut med pilen.
  const legend_ = data.teckenforklaring;
  const layerGroups = [];
  for (const entry of data.teckenforklaring) {
    let group = layerGroups.find((g) => g.grupp === entry.grupp);
    if (!group) layerGroups.push(group = { grupp: entry.grupp, namn: entry.gruppnamn, rader: [] });
    group.rader.push(entry);
  }
  const folds = new Map(); // grupp -> utfälld (true/false), när läsaren själv har fällt ut eller ihop den
  const layerList = document.getElementById("lagerlista");
  const resetButton = document.getElementById("aterstall-lager");
  const layerButton = document.getElementById("lager-knapp");

  function checkbox(entries, label) {
    const box = document.createElement("input");
    box.type = "checkbox";
    const shown = entries.filter(textMap.isShown).length;
    box.checked = shown === entries.length;
    box.indeterminate = shown > 0 && shown < entries.length;
    box.setAttribute("aria-label", `Visa ${label} i kartan`);
    box.addEventListener("change", () => {
      textMap.setShown(entries, box.checked);
      drawLayers();
    });
    return box;
  }

  function drawLayers() {
    const theme = textMap.theme();
    // fokus stannar på samma kryssruta när listan ritas om
    const focused = document.activeElement && layerList.contains(document.activeElement)
      ? document.activeElement.dataset.lager : null;
    layerList.textContent = "";
    for (const group of layerGroups) {
      const inView = textMap.inView(group.grupp) && !!theme;
      const single = group.rader.length === 1 && (group.rader[0].varde || "") === group.namn;
      const open = !single && (folds.has(group.grupp) ? folds.get(group.grupp) : inView);
      const item = document.createElement("li");
      item.className = "lagergrupp";
      item.classList.toggle("i-vyn", inView);
      item.classList.toggle("oppen", open);
      item.classList.toggle("slackt", !group.rader.some(textMap.isShown));
      const head = document.createElement("div");
      head.className = "lagerrubrik";
      if (!single) {
        const fold = document.createElement("button");
        fold.type = "button";
        fold.className = "fall";
        fold.dataset.lager = `fall:${group.grupp}`;
        fold.setAttribute("aria-expanded", String(open));
        fold.setAttribute("aria-label", `Visa lagren i ${group.namn}`);
        fold.addEventListener("click", () => { folds.set(group.grupp, !open); drawLayers(); });
        head.appendChild(fold);
      }
      const label = document.createElement("label");
      const box = checkbox(group.rader, group.namn);
      box.dataset.lager = `grupp:${group.grupp}`;
      label.appendChild(box);
      if (single) label.appendChild(legendSwatch(group.rader[0], data.svg));
      label.appendChild(Object.assign(document.createElement("span"), { className: "namn", textContent: group.namn }));
      if (inView) {
        label.appendChild(Object.assign(document.createElement("span"),
          { className: "vy-tecken", textContent: "i vyn", title: "Temat som avsnittet du läser visar" }));
      }
      head.appendChild(label);
      item.appendChild(head);
      if (open) {
        const rows = document.createElement("ul");
        for (const entry of group.rader) {
          const row = document.createElement("li");
          const shown = textMap.isShown(entry);
          row.classList.toggle("slackt", !shown);
          const rowLabel = document.createElement("label");
          const text = entry.varde || "innehållstyp ej vald";
          const rowBox = checkbox([entry], text);
          rowBox.dataset.lager = `rad:${legendKey(entry)}`;
          rowLabel.append(rowBox, legendSwatch(entry, data.svg), document.createTextNode(text));
          row.appendChild(rowLabel);
          rows.appendChild(row);
        }
        item.appendChild(rows);
      }
      layerList.appendChild(item);
    }
    drawStatusLegend();
    if (focused) {
      const again = [...layerList.querySelectorAll("[data-lager]")].find((e) => e.dataset.lager === focused);
      if (again) again.focus();
    }
    const changed = textMap.changedLayers();
    const themeName = theme === BOUNDARY ? "Planområdet" : (themes.find((t) => t.grupp === theme) || {}).namn || "Hela planen";
    document.getElementById("lager-vy").textContent = changed
      ? `Vyn: ${themeName}, med ${changed} lager som du har ändrat`
      : `Vyn: ${themeName}`;
    resetButton.disabled = !changed;
    // en diskret prick på knappen i kartan: kartan visar något annat än vyn
    layerButton.classList.toggle("andrad", changed > 0);
    layerButton.title = changed ? "Kartans lager (du har tänt eller släckt lager)" : "Kartans lager";
  }
  // Användningsstatusen i mark- och vattenanvändningen (befintlig, utvecklad, ny): bara en förklaring, i neutral grå,
  // eftersom färgen säger vad det är och styrkan och kanten om det är nytt. Visas när någon mark- och
  // vattenanvändning syns.
  function drawStatusLegend() {
    const statuses = data.anvandningsstatus || [];
    if (!statuses.length || !legend_.some((e) => e.grupp === LAND_USE && textMap.isShown(e))) return;
    const item = document.createElement("li");
    item.className = "statusforklaring";
    item.appendChild(Object.assign(document.createElement("div"),
      { className: "statusrubrik", textContent: "Användningsstatus" }));
    const rows = document.createElement("ul");
    for (const entry of statuses) {
      const row = document.createElement("li");
      row.append(legendSwatch(entry, data.svg), Object.assign(document.createElement("span"),
        { textContent: entry.text }));
      rows.appendChild(row);
    }
    item.appendChild(rows);
    layerList.appendChild(item);
  }
  resetButton.addEventListener("click", () => {
    textMap.resetLayers();
    folds.clear();
    drawLayers();
    layerList.focus();
  });


  function showInfo(found) {
    info.textContent = "";
    if (!found.length) {
      info.hidden = true;
      return;
    }
    const close = document.createElement("button");
    close.type = "button";
    close.className = "stang";
    close.textContent = "Stäng";
    close.addEventListener("click", () => { info.hidden = true; });
    info.appendChild(close);
    for (const props of found.slice(0, 5)) {
      const heading = document.createElement("h3");
      heading.textContent = describe(props);
      info.appendChild(heading);
      const sections = textMap.sectionsFor(props.id).filter((s) => anchors.some((a) => a.name === s.bokmarke));
      const list = document.createElement("ul");
      if (!sections.length) {
        const item = document.createElement("li");
        item.textContent = "Inget avsnitt i planhandlingen är kopplat hit.";
        list.appendChild(item);
      }
      for (const section of sections) {
        const item = document.createElement("li");
        const link = document.createElement("button");
        link.type = "button";
        link.className = "lank";
        link.textContent = section.rubrik || "Avsnitt utan rubrik";
        link.addEventListener("click", () => goTo(section.bokmarke));
        item.appendChild(link);
        list.appendChild(item);
      }
      info.appendChild(list);
    }
    info.hidden = false;
  }

  setUpSearch({ anchors, sectionsByName, pages, goTo,
    showBlock(block) {
      // stycket strax ovanför läslinjen, och avsnittet det står i visas i kartan
      const sectionElement = block.closest(`section[id^="${PREFIX}"]`);
      chosen = sectionElement && anchors.some((a) => a.name === sectionElement.id) ? sectionElement.id : null;
      if (wheel) wheel.stop();
      const top = block.getBoundingClientRect().top - textBox.getBoundingClientRect().top + textBox.scrollTop;
      textBox.scrollTo({ top: Math.max(0, top - textBox.clientHeight * 0.2), behavior: smooth() });
      update();
      closeToc();
    } });

  let pending = false;
  textBox.addEventListener("scroll", () => {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => { pending = false; update(); });
  });
  document.getElementById("hela-planen").addEventListener("click", () => textMap.showAll());
  setUpToc();
  setUpZoom(view);
  setUpLayerPanel(map);
  setUpQuietTools(textBox);
  const wheel = setUpSmoothWheel(textBox);
  // Texten eller kartan fälls in eller ut: kartan får en ny storlek. Medan texten är infälld visar kartan avsnittet
  // som man läste (eller väljer i innehållsförteckningen), och när texten fälls ut igen står den vid det avsnittet.
  divider.onFold = (fold, before) => {
    requestAnimationFrame(() => (before === "karta" ? textMap.refit() : map.updateSize()));
    if (fold === "text" && current) chosen = current;
    if (before === "text") {
      const anchor = anchors.find((a) => a.name === current);
      if (anchor) requestAnimationFrame(() => { textBox.scrollTop = position(anchor) - 16; });
    }
  };
  current = undefined;
  update();
  window.textkarta = { map, textMap, anchors, data }; // för felsökning och prov
}

// plan.json, när plan.js saknas. Från disken går det inte att hämta filer: säg det i stället för att stanna.
async function loadPlan() {
  if (location.protocol === "file:") {
    throw new Error("filen plan.js saknas. Exportera webbkartan igen med Rita Översiktsplan.");
  }
  return (await fetch("plan.json")).json();
}

function reportFailure(error) {
  const pages = document.getElementById("sidor");
  pages.setAttribute("role", "alert");
  pages.textContent = `Webbkartan kunde inte startas: ${error.message}`;
  console.error(error);
}
// En sida som har en egen karta (<html data-annan-karta>) startar själv, med sin karta.
window.Textkarta = { start, createTextMap, featureStyles, reportFailure, checkChanged, wmsParams };
if (!document.documentElement.hasAttribute("data-annan-karta")) start().catch(reportFailure);
})();
