/* Hand-drawn warm bakery & Christmas line-art SVG illustrations */
window.DessertIllustrations = (() => {
  const brandCupcake = () => `
    <svg width="24" height="24" viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <path d="M8 17h16l-2.2 10H10.2L8 17z" fill="#F2D7B6" stroke="#3A251B" stroke-width="1.6" stroke-linejoin="round"/>
      <path d="M6.5 16.5c0-3.3 2.8-5.5 5.5-5.5 1-2.5 3.1-4 5-4 2.4 0 4.2 1.7 4.7 4.1 2.4.4 4.3 2.5 4.3 5.4H6.5z" fill="#F7CFD4" stroke="#3A251B" stroke-width="1.6" stroke-linejoin="round"/>
      <circle cx="16.5" cy="6" r="2.3" fill="#B84A39" stroke="#3A251B" stroke-width="1.3"/>
      <path d="M12 20v4M16 20v4M20 20v4" stroke="#8F6B56" stroke-width="1.2" stroke-linecap="round"/>
    </svg>`;

  const gingerbread = (size = 86) => `
    <svg width="${size}" height="${size}" viewBox="0 0 100 100" fill="none" aria-hidden="true">
      <circle cx="50" cy="27" r="14" fill="#D59B6A" stroke="#3A251B" stroke-width="2.4"/>
      <path d="M36 42c-10 0-18 4-18 10s6 8 13 8h6v22c0 5 3 8 7 8s6-4 6-10v-8h0v8c0 6 2 10 6 10s7-3 7-8V60h6c7 0 13-2 13-8s-8-10-18-10H36z" fill="#D59B6A" stroke="#3A251B" stroke-width="2.4" stroke-linejoin="round"/>
      <circle cx="45" cy="25" r="2.1" fill="#3A251B"/>
      <circle cx="55" cy="25" r="2.1" fill="#3A251B"/>
      <path d="M44 32c3 3 9 3 12 0" stroke="#FFFDF9" stroke-width="2.2" stroke-linecap="round"/>
      <circle cx="50" cy="51" r="2.5" fill="#B84A39"/>
      <circle cx="50" cy="61" r="2.5" fill="#3F6F5B"/>
      <path d="M26 47c2 3 2 6 0 9M74 47c-2 3-2 6 0 9" stroke="#FFFDF9" stroke-width="2" stroke-linecap="round"/>
    </svg>`;

  const christmasTreeCookie = (size = 94) => `
    <svg width="${size}" height="${size}" viewBox="0 0 100 100" fill="none" aria-hidden="true">
      <path d="M50 10l3.5 7 7.5 1-5.5 5.2 1.4 7.3L50 27l-6.9 3.5 1.4-7.3L39 18l7.5-1L50 10z" fill="#E3B354" stroke="#3A251B" stroke-width="2" stroke-linejoin="round"/>
      <path d="M50 26L28 52h11L22 76h56L61 52h11L50 26z" fill="#6B9E87" stroke="#3A251B" stroke-width="2.4" stroke-linejoin="round"/>
      <rect x="44" y="76" width="12" height="14" rx="2" fill="#B57B52" stroke="#3A251B" stroke-width="2.2"/>
      <path d="M36 47c8 5 18 5 28 0M30 66c12 6 28 6 40 0" stroke="#FFFDF9" stroke-width="2.4" stroke-linecap="round"/>
      <circle cx="46" cy="40" r="2.8" fill="#D96B78"/>
      <circle cx="56" cy="58" r="2.8" fill="#FFFDF9"/>
      <circle cx="40" cy="62" r="2.8" fill="#E3B354"/>
    </svg>`;

  const candyCane = (size = 78) => `
    <svg width="${size}" height="${size}" viewBox="0 0 90 90" fill="none" aria-hidden="true">
      <path d="M55 76V34c0-11-9-19-19-19s-18 8-18 18" stroke="#FFFDF9" stroke-width="13" stroke-linecap="round"/>
      <path d="M55 76V34c0-11-9-19-19-19s-18 8-18 18" stroke="#3A251B" stroke-width="15.5" stroke-linecap="round" opacity="0.9"/>
      <path d="M55 76V34c0-11-9-19-19-19s-18 8-18 18" stroke="#FFFDF9" stroke-width="11" stroke-linecap="round"/>
      <path d="M50 64l10-5M50 50l10-5M50 36l10-5M36 16l5 9M21 25l8 5" stroke="#B84A39" stroke-width="4.5" stroke-linecap="round"/>
    </svg>`;

  const macaron = (size = 80, topColor = "#E6959F") => `
    <svg width="${size}" height="${size}" viewBox="0 0 90 90" fill="none" aria-hidden="true">
      <path d="M16 41c0-14 13-22 29-22s29 8 29 22H16z" fill="${topColor}" stroke="#3A251B" stroke-width="2.3" stroke-linejoin="round"/>
      <rect x="14" y="41" width="62" height="9" rx="4.5" fill="#F8E7CF" stroke="#3A251B" stroke-width="2.1"/>
      <path d="M16 50h58c0 12-13 18-29 18s-29-6-29-18z" fill="${topColor}" stroke="#3A251B" stroke-width="2.3" stroke-linejoin="round"/>
      <path d="M26 28c6-4 14-5 20-4" stroke="#FFFDF9" stroke-width="2.2" stroke-linecap="round"/>
    </svg>`;

  const croissant = (size = 84) => `
    <svg width="${size}" height="${size}" viewBox="0 0 100 100" fill="none" aria-hidden="true">
      <path d="M18 61c4-20 19-31 32-31s28 11 32 31c-6 4-13 4-18 1-4 4-9 5-14 5s-10-1-14-5c-5 3-12 3-18-1z" fill="#DFAA68" stroke="#3A251B" stroke-width="2.3" stroke-linejoin="round"/>
      <path d="M36 33l4 30M64 33l-4 30M50 30v36" stroke="#3A251B" stroke-width="1.8" stroke-linecap="round"/>
      <path d="M44 40c3-2 9-2 12 0" stroke="#FFFDF9" stroke-width="2" stroke-linecap="round"/>
    </svg>`;

  const compassWatermark = () => `
    <svg width="78" height="78" viewBox="0 0 80 80" fill="none" aria-hidden="true">
      <circle cx="40" cy="40" r="32" stroke="#C7B29B" stroke-width="1.2" stroke-dasharray="3 3"/>
      <circle cx="40" cy="40" r="22" stroke="#C7B29B" stroke-width="1"/>
      <path d="M40 12l5 23 23 5-23 5-5 23-5-23-23-5 23-5z" fill="rgba(212,148,58,0.12)" stroke="#B0987F" stroke-width="1.2"/>
      <text x="36.5" y="10" font-size="8" fill="#9E8572" font-family="Georgia,serif">N</text>
    </svg>`;

  return { brandCupcake, gingerbread, christmasTreeCookie, candyCane, macaron, croissant, compassWatermark };
})();
