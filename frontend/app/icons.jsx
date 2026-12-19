const paths = {
  library: <><rect x="3" y="4" width="7" height="16" rx="1.5"/><rect x="13" y="4" width="7" height="16" rx="1.5"/><path d="M5 8h3m7 8h3"/></>,
  workspace: <><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16m6-16v16"/></>,
  chart: <><path d="M4 20V5m0 15h16M8 16v-4m5 4V8m5 8V4"/></>,
  upload: <><path d="M12 16V4m-5 5 5-5 5 5"/><path d="M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/></>,
  file: <><path d="M6 3h8l5 5v13H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"/><path d="M14 3v6h5M8 13h7m-7 4h5"/></>,
  spark: <><path d="m12 2 2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2L12 2Z"/></>,
  arrow: <><path d="M4 12h15m-6-6 6 6-6 6"/></>,
  chevron: <path d="m9 18 6-6-6-6"/>,
  down: <path d="m6 9 6 6 6-6"/>,
  search: <><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></>,
  moon: <path d="M20 15.5A9 9 0 0 1 8.5 4a9 9 0 1 0 11.5 11.5Z"/>,
  sun: <><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/></>,
  check: <path d="m4 12 5 5L20 6"/>,
  chat: <path d="M4 5h16v12H9l-5 4V5Z"/>,
  send: <><path d="m3 3 19 9-19 9 4-9-4-9Zm4 9h15"/></>,
  layers: <><path d="m12 3 10 5-10 5L2 8l10-5Zm-10 9 10 5 10-5M2 16l10 5 10-5"/></>,
  clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/></>,
  zoom: <><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M7 10h6m-3-3v6"/></>
};
export function Icon({name,size=20}) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}
export function Brand() {
  return <span className="brandmark"><svg viewBox="0 0 40 40" fill="none" aria-hidden="true"><path d="M10 8h13l7 7v16H10z" stroke="white" strokeWidth="2.5" strokeLinejoin="round"/><path d="M23 8v8h7M14 21h9m-9 5h6" stroke="white" strokeWidth="2.3" strokeLinecap="round"/><circle cx="26" cy="25" r="5" fill="#7664ed" stroke="white" strokeWidth="2"/><path d="m30 29 4 4" stroke="white" strokeWidth="2.5" strokeLinecap="round"/></svg></span>;
}
export function HeroArt() {
  return <svg className="heroart" viewBox="0 0 320 215" fill="none" aria-hidden="true">
    <defs><linearGradient id="paper" x1="70" y1="25" x2="250" y2="200" gradientUnits="userSpaceOnUse"><stop stopColor="#fff"/><stop offset="1" stopColor="#eeebff"/></linearGradient><linearGradient id="bar" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#a99bff"/><stop offset="1" stopColor="#6550df"/></linearGradient></defs>
    <circle cx="164" cy="108" r="91" fill="#e6e1ff"/><circle cx="164" cy="108" r="75" stroke="#c9bfff" strokeDasharray="3 5"/>
    <g transform="rotate(-13 133 105)"><rect x="67" y="35" width="118" height="150" rx="10" fill="#c3b8ff"/><path d="M82 57h74m-74 11h59m-59 11h68m-68 11h43" stroke="#a294ef" strokeWidth="4" strokeLinecap="round"/></g>
    <g transform="rotate(8 186 106)"><rect x="113" y="27" width="133" height="160" rx="10" fill="#b5a7f2" opacity=".45"/><rect x="110" y="23" width="133" height="160" rx="10" fill="url(#paper)" stroke="#b9aaff" strokeWidth="1.5"/><path d="M127 43h55m-55 10h89" stroke="#b6aafa" strokeWidth="4" strokeLinecap="round"/><path d="M128 133h92" stroke="#d3caff" strokeWidth="2"/><rect x="135" y="103" width="15" height="29" rx="3" fill="#aa9afa"/><rect x="157" y="90" width="15" height="42" rx="3" fill="#8c79f0"/><rect x="179" y="76" width="15" height="56" rx="3" fill="#705ae4"/><rect x="201" y="64" width="15" height="68" rx="3" fill="#5140c3"/><path d="M128 150h72m-72 10h51" stroke="#c4b9f7" strokeWidth="4" strokeLinecap="round"/></g>
    <g transform="translate(218 139) rotate(-15)"><circle cx="19" cy="19" r="17" fill="#7965e9" stroke="#fff" strokeWidth="4"/><path d="m31 31 16 16" stroke="#6854d9" strokeWidth="8" strokeLinecap="round"/><path d="m12 19 5 5 10-11" stroke="white" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/></g>
    <path d="m48 45 2 7 7 2-7 2-2 7-2-7-7-2 7-2zM270 52l2 6 6 2-6 2-2 6-2-6-6-2 6-2z" fill="#8c79ed"/>
  </svg>;
}
