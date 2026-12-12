
var ie  = document.all  ? 1 : 0;
var dontpassgo    = 0;

function emo_pop()
{
	window.open('index.'+ipb_var_phpext+'?act=legends&CODE=emoticons&s='+ipb_var_s,'Legends','width=250,height=500,resizable=yes,scrollbars=yes'); 
}
function bbc_pop()
{
	window.open('index.'+ipb_var_phpext+'?act=legends&CODE=bbcode&s='+ipb_var_s,'Legends','width=700,height=500,resizable=yes,scrollbars=yes'); 
}


function hl(cb)
{
	if (ie)
	{ 
		while (cb.tagName != "TR")
		{
			cb = cb.parentElement;
		}
	}
	else
	{
		 while (cb.tagName != "TD")
		 {
			 cb = cb.parentNode;
		 }
	}
		 
	cb.className = 'hlight';
   
}

function dl(cb)
{
   if (ie)
   {
	   while (cb.tagName != "TR")
	   {
		   cb = cb.parentElement;
	   }
   }
   else
   {
	   while (cb.tagName != "TD")
	   {
		   cb = cb.parentNode;
	   }
   }
   cb.className = 'dlight';
}

function cca(cb)
{
   if (cb.checked)
   {
	   hl(cb);
   }
   else
   {
	   dl(cb);
   }
}
	   
function CheckAll(cb)
{
	var fmobj = document.mutliact;
	for (var i=0;i<fmobj.elements.length;i++)
	{
		var e = fmobj.elements[i];
		if ((e.name != 'allbox') && (e.type=='checkbox') && (!e.disabled))
		{
			e.checked = fmobj.allbox.checked;
			if (fmobj.allbox.checked)
			{
			   hl(e);
			}
			else
			{
			   dl(e);
			}
		}
	}
}


function sure(thelang){
	if(!thelang) {
		thelang = "Are you sure?";
	}
	var name = confirm(thelang)
	if (name == true)
	{
		return true;
	}
	else
	{
		return false;
	}
}