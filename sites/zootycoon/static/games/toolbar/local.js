var ToolBar_Supported = ToolBar_Supported ;
if (ToolBar_Supported != null && ToolBar_Supported == true)
{
	//To Turn on/off Frame support, set Frame_Supported = true/false.
	Frame_Supported = false;

	// Customize default ICP menu color - bgColor, fontColor, mouseoverColor
	setDefaultICPMenuColor("#000000", "white", "red");

	// Customize toolbar background color
	setToolbarBGColor("white");

	// display ICP Banner
	setICPBanner("http://www.microsoft.com/games/toolbar/tbLogo.gif","/isapi/gomscom.asp?target=/games/","Microsoft Games Home") ;

	//Home
	addICPMenu("mnuHome","Home","","http://www.microsoft.com/games/");

	//Games
	addICPMenu("mnuXBOXGames","Xbox Games","","http://www.microsoft.com/games/Xbox/gameslist_date.asp");
	addICPMenu("mnuPCGames","PC Games","","http://www.microsoft.com/games/PC/gameslist_date.asp");

	//Search
	addICPMenu("mnuSearch","Search","","http://search.microsoft.com/us/products/games/searchMS25.asp");

	//Z
//	addICPMenu("mnuZ","<TABLE BORDER=\"0\" STYLE=\"cursor:default;display:inline;\" CELLPADDING=\"0\" CELLSPACING=\"0\"><TR><TD WIDTH=\"300px\" ALIGN=\"right\"><A HREF=\"http://www.microsoft.com/games/mylink\"><IMG BORDER=\"0\" ALIGN=\"absmiddle\" SRC=\"http://www.microsoft.com/games/home/images/icons/new.gif\"> <FONT COLOR=\"#FFFFFF\" SIZE=\"1\">Z</FONT></A></TD></TR></TABLE>","","");

}