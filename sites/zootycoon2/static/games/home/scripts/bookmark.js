function bookmark_Page()
{
	if (navigator.appName == "Microsoft Internet Explorer" && parseInt(navigator.appVersion) >= 4) {
		window.external.AddFavorite(document.URL,document.title);
	}
	else
		alert("Your Web browser does not support the setting of bookmarks from script.\nPlease bookmark this page using your browser menu.  Thank you.");
}
