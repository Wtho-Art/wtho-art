(() => {
    const language = document.documentElement.lang;
    const url = new URL(location.href);
    const legacy = url.searchParams.get("lang");
    if (legacy === "en" || legacy === "de") {
      url.searchParams.delete("lang");
      url.pathname = (legacy === "en" ? "/en" : "") + "/images/exhibitions/";
      if (language !== legacy) {
        location.replace(url);
        return;
      }
      history.replaceState(null, "", url);
    }
    if (url.searchParams.get("archive") === "open") {
      document.querySelector("nav a").search = "?archive=open";
    }
    const galleries = {
      iphofen: [
        {src:"/images/exhibitions/iphofen-portrait.jpg", de:"Thorsten Weitz vor seinen Werken in Iphofen", en:"Thorsten Weitz with his paintings in Iphofen"},
        {src:"/images/exhibitions/iphofen.jpg", de:"Drei Gemälde an der Sandsteinwand der ArtLounge", en:"Three paintings on the sandstone wall at ArtLounge"},
        {src:"/images/exhibitions/iphofen-profil.jpg", de:"Thorsten Weitz im Profil vor seinen Werken in Iphofen", en:"Thorsten Weitz in profile in front of his paintings in Iphofen"}
      ],
      schwetzingen: [
        {src:"/images/exhibitions/ausstellung.jpg", de:"Thorsten Weitz neben gerahmten Werken in Schwetzingen", en:"Thorsten Weitz beside framed works in Schwetzingen"}
      ]
    };
    const captions = Object.entries(galleries).map(([id, photos]) => {
      const section = document.getElementById(id);
      const frame = section.querySelector(".gallery-main");
      const main = frame.querySelector("img");
      const thumbs = section.querySelector(".thumbs");
      function update() {
        const index = photos.findIndex(photo => main.src.endsWith(photo.src));
        main.alt = photos[index][language];
        thumbs.querySelectorAll("button").forEach((button, i) => {
          button.setAttribute("aria-label", (i+1) + " / " + photos.length + " · " + photos[i][language]);
          button.setAttribute("aria-pressed", i === index);
        });
      }
      if (photos.length > 1) {
        photos.forEach(photo => {
          const button = document.createElement("button");
          const img = new Image();
          img.src = photo.src;
          img.alt = "";
          button.append(img);
          thumbs.append(button);
        });
        new MutationObserver(update).observe(main, {attributes:true, attributeFilter:["src"]});
        WthoContent.bindGallery(photos.map(photo => photo.src), {frame, main, thumbs, keys:"local"});
      }
      return update;
    });
    captions.forEach(update => update());
})();
