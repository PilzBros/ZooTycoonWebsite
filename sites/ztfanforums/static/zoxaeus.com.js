function getPage()
{
    var c = 'i';
    var b = 'l';
    var y = 'k';
    var x = 'c';
    var a = 'c';
    
    return a + b + c + x + y;
}

function pcNav(url) 
{
    var x = '/' + getPage() + url;
    window.parent.location.href = x;
}

function slNav(url) {
    window.parent.location.href = url;
}

function dtNav(url) {
    window.scroll(0, 0);    
    window.open(url);
}



