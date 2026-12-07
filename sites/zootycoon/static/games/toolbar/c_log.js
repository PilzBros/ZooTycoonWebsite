	var logging;
	logging = new Image();
	var sRF = escape(window.document.referrer);
	var sTP = window.location.href.toLowerCase();
	sTP = escape(sTP.replace(/^.{0,8}microsoft\.com/i,"http://www.microsoft.com"));
	logging.src="http://c2.microsoft.com/c.gif?DI=1336&PI=59666&PS=59667&NC=1222&NA=1154&RF=" + sRF + "&TP=" + sTP;
