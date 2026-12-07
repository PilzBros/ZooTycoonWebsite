var strQS = "";

function pcSetPostCardOptions(s)
{
  strQS = s;
}

function pcClear()
{
  strQS = "";
}

function pcSetScreenShots(i1,u1,i2,u2,i3,u3)
{
  strQS += "action=" + escape("option") +
                  "&optss1=" + escape(i1) +
                  "&optss2=" + escape(i2) +
                  "&optss3=" + escape(i3) +
                  "&optURL1=" + escape(u1) +
                  "&optURL2=" + escape(u2) +
                  "&optURL3=" + escape(u3) + "&";
}

function pcSetPostCard(p)
{
  strQS += "postcard=" + escape(p) + "&";
}

function pcSetLink(l)
{
  strQS += "link=" + escape(l) + "&";
}

function pcSetTextColor(c)
{
  strQS += "textColor=" + escape(c) + "&";
}

function pcSendPostCard()
{
  window.open("/games/zootycoon/converterrex/postcard/send.asp?" + strQS,
              "winPostcard",
              "toolbar=no,titlebar=no,location=no,directories=no,status=no,menubar=no,resizable=no,copyhistory=no,fullscreen=no,scrollbars=no,top=150,left=190,width=534,height=318");
}
