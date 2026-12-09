function centerWindowX(width)
{
	if (document.all) 
		var xMax = screen.width;
	else if (document.layers) 
		var xMax = window.outerWidth + window.screenX; 
	else 
		var xMax = 800; 

	return (xMax - width)/2; 
}

function centerWindowY(height)
{
	if (document.all) 
		var yMax = screen.height; 
	else if (document.layers) 
		var yMax = window.outerHeight + window.screenY; 
	else 
		var yMax = 600; 

	return (yMax - height)/2; 
}

function popUpCenterScreen(url, windowName, width, height, scrollbarYesNo, resizeableYesNo, statusbarYesNo, locationbarYesNo, toolbarYesNo, menubarYesNo, titlebarYesNo, otherParams)
{
	window.open(url, windowName, "scrollbars=" + scrollbarYesNo + ",width=" + width + ",height=" + height + ",resizeable=" + resizeableYesNo + ",status=" + statusbarYesNo + ",location=" + locationbarYesNo + ",toolbar=" + toolbarYesNo + ",menubar=" + menubarYesNo + ",titlebar=" + titlebarYesNo + ",screenX=" + centerWindowX(width) + ",screenY=" + centerWindowY(height) + ",top=" + centerWindowY(height) + ",left=" + centerWindowX(width) + (String(otherParams).length>0?","+otherParams:""));
}
