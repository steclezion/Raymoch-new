const GA_ID = "G-6346MQGBBK";

window.dataLayer = window.dataLayer || [];

window.gtag = function () {
    window.dataLayer.push(arguments);
};

window.gtag("js", new Date());
window.gtag("config", GA_ID);

if (!document.getElementById("google-analytics")) {
    const script = document.createElement("script");

    script.id = "google-analytics";
    script.async = true;
    script.src = `https://www.googletagmanager.com/gtag/js?id=${GA_ID}`;

    document.head.appendChild(script);
}