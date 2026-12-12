<html>
<head>
<script>
if (!document.layers&&!document.all&&!document.getElementById)
event="test"
function showtip(current,e,text){

if (document.all||document.getElementById){
thetitle=text.split('<br>')
if (thetitle.length>1){
thetitles=''
for (i=0;i<thetitle.length;i++)
thetitles+=thetitle[i]
current.title=thetitles
}
else
current.title=text
}

else if (document.layers){
document.tooltip.document.write('<layer bgColor="white" style="border:1px solid black;font-size:12px;">'+text+'</layer>')
document.tooltip.document.close()
document.tooltip.left=e.pageX+5
document.tooltip.top=e.pageY+5
document.tooltip.visibility="show"
}
}
function hidetip(){
if (document.layers)
document.tooltip.visibility="hidden"
}

</script>
<style>
body, p, td {font-family: Verdana, Arial, Helvetica, sans-serif; font-size: 8pt; color: #000000; 
scrollbar-face-color: #dadada; 
                scrollbar-shadow-color: #000000; 
                scrollbar-highlight-color: #FFFFFF; 
                scrollbar-3dlight-color: #000000; 
                scrollbar-darkshadow-color: #dadada; 
                scrollbar-track-color: #FFFFFF; 
                scrollbar-arrow-color: #000000; }
    </style>
 </head>          
 <body topmargin="0" leftmargin="0" link="#000080" vlink="#000080" alink="#000080" bgcolor="#FFFFFF">

           <div align="center">
             <center>
             <table border="0" cellpadding="0" cellspacing="0" style="border-collapse: collapse" bordercolor="#111111" width="100%" id="AutoNumber17">
             <tr>
                 <td width="100%" valign="top" background="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/nnet2002_toolbar_bg.gif">
                 <table border="0" cellpadding="0" cellspacing="0" style="border-collapse: collapse" bordercolor="#111111" id="AutoNumber20" width="760">
                   <tr>
                     <td valign="top" width="1">
                     <map name="FPMap0">
                     <area href="http://www.zoo-tek.com/forums/works/browse.php" onMouseover="showtip(this,event,'Return home');" onMouseout="hidetip()" shape="rect" coords="39, 3, 63, 27">
                     <area href="http://www.zoo-tek.com/forums/works/browse.php?mod=signup" onMouseover="showtip(this,event,'New Member Sign-up');" onMouseout="hidetip()" shape="rect" coords="65, 2, 90, 27">
                     <area href="http://www.zoo-tek.com/forums/works/browse.php?mod=archive" onMouseover="showtip(this,event,'Latest Article Submission');" onMouseout="hidetip()" shape="rect" coords="93, 3, 124, 27">
                     <area href="http://www.zoo-tek.com/forums/works/browse.php?mod=submit" onMouseover="showtip(this,event,'Submit your article');" onMouseout="hidetip()" shape="rect" coords="121, 3, 152, 27">
                     <area href="http://www.zoo-tek.com/forums/works/browse.php?mod=members" onMouseover="showtip(this,event,'NePHP Member List');" onMouseout="hidetip()" shape="rect" coords="155, 3, 179, 27">
                     <area href="http://www.zoo-tek.com/forums/works/browse.php?mod=profile" onMouseover="showtip(this,event,'My Profile');" onMouseout="hidetip()" shape="rect" coords="185, 2, 210, 27">
                     <area href="http://www.zoo-tek.com/forums/works/help.html" shape="rect" onMouseover="showtip(this,event,'Click here for additional help');" onMouseout="hidetip()" coords="260, 3, 277, 20">
                     </map>
                     <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/nnet2002_toolbar.gif" width="360" height="78" usemap="#FPMap0"></td>
                     <td valign="top">
                     <form method="POST" action="browse.php">
                     <input type=hidden name=mod value="find">
					<div align="right">
                         <table border="0" cellpadding="0" cellspacing="0" style="border-collapse: collapse" bordercolor="#111111" id="AutoNumber21">
                           <tr>
                             <td valign="top">
                             <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/nnet2002_toolbar_quiksearch.gif" width="84" height="36">&nbsp;&nbsp;
                             </td>
                             <td><input type="text" name="keywords" size="20"></td>
                             <td valign="top">
                             <input border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/nnet2002_toolbar_go.gif" name="I1" width="27" height="36" type="image"></td>
                           </tr>
                         </table>
                       </div>
                     </form>
                     <p>&nbsp;</td>
                   </tr>
                 </table>
                 </td>
               </tr>
               <tr>
                 <td width="100%" valign="top">
                 <div align="left">
                   <table border="0" cellpadding="0" cellspacing="0" style="border-collapse: collapse" bordercolor="#111111" width="760" id="AutoNumber22">
                     <tr>
                       <td valign="top" width="1"><img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/trans.gif" width="177" height="1"></td>
                       <td valign="top"><img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/trans.gif" width="208" height="1"></td>
                       <td valign="top" width="1">
                       <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/trans.gif" width="177" height="1"></td>
                     </tr>
                     <tr>
                       <td valign="top">&nbsp;</td>
                       <td valign="top">&nbsp;</td>
                       <td valign="top">&nbsp;</td>
                     </tr>
                     <tr>
                       <td valign="top">  </td>
                       <td valign="top">
                   &nbsp;<b>Categories</b> </td>
                       <td valign="top">
                       <div align="right">
                         <table border="0" cellpadding="0" cellspacing="0" width="98%" id="AutoNumber24">
                           <tr>
                             <td width="100%"><b>&nbsp;</b></td>
                           </tr>
                         </table>
                       </div>
                       </td>
                     </tr>
                     <tr>
                       <td valign="top">
                       <div align="center">
                         <center>
                         <table border="0" cellpadding="0" cellspacing="0" width="94%" id="AutoNumber25">
                         
                           </table>
                         </center>
                       </div>
                       </td>
                       <td valign="top" bgcolor="#F1F2F6">
                       <div align="center">
                         <center>
                         <table border="0" cellpadding="0" cellspacing="0" style="border-collapse: collapse" bordercolor="#111111" width="98%" id="AutoNumber26">
                           <tr>
                             <td width="100%">&nbsp;<br>
&nbsp;</td>
                           </tr>
                           <tr>
                             <td width="100%">
                             <table border="0" cellpadding="0" cellspacing="0" style="border-collapse: collapse" bordercolor="#111111" width="100%" id="AutoNumber27">
                               <tr>
 <td width="100%" valign="top"> <tr>
<td width="100%" valign="middle" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" height=18>
<b>&nbsp;<a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=3" style="text-decoration: none"><font color="#008000">Zoo Tek Nature Encylopedia</font></a></b></td>
</tr>
<tr>
<td width="100%" valign="middle" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" height=18>
<b>&nbsp;<a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=8" style="text-decoration: none"><font color="#008000">Introduction</font></a></b></td>
</tr>

                               <tr>
<td width="100%" valign="middle" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" height=18>
<b>&nbsp;<a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=2" style="text-decoration: none"><font color="#008000">Zoo Tycoon Brains Trust</font></a></b></td>
</tr>
<tr>
<td width="100%" valign="top" bgcolor="#DEDEDE" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" bordercolor="#808080">
&nbsp;&nbsp;<img src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif">&nbsp;<font size="1" face="Verdana"><a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=4"  style="text-decoration: none">Animals</a></font></td>
</tr>
<tr>
<td width="100%" valign="top" bgcolor="#DEDEDE" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" bordercolor="#808080">
&nbsp;&nbsp;<img src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif">&nbsp;<font size="1" face="Verdana"><a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=5"  style="text-decoration: none">Plants&nbsp;&&nbsp;Rocks</a></font></td>
</tr>
<tr>
<td width="100%" valign="middle" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" height=18>
<b>&nbsp;<a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=7" style="text-decoration: none"><font color="#008000">Zoo Tek Fantasy Encyclopedia</font></a></b></td>
</tr>
<tr>
<td width="100%" valign="top" bgcolor="#DEDEDE" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" bordercolor="#808080">
&nbsp;&nbsp;<img src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif">&nbsp;<font size="1" face="Verdana"><a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=9"  style="text-decoration: none">Dougal&nbsp;Dixon&nbsp;Creatures</a></font></td>
</tr>
<tr>
<td width="100%" valign="top" bgcolor="#DEDEDE" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" bordercolor="#808080">
&nbsp;&nbsp;<img src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif">&nbsp;<font size="1" face="Verdana"><a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=11"  style="text-decoration: none">Mythical&nbsp;Creatures</a></font></td>
</tr>
<tr>
<td width="100%" valign="top" bgcolor="#DEDEDE" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" bordercolor="#808080">
&nbsp;&nbsp;<img src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif">&nbsp;<font size="1" face="Verdana"><a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=12"  style="text-decoration: none">Science&nbsp;Fiction&nbsp;Creatures</a></font></td>
</tr>
<tr>
<td width="100%" valign="top" bgcolor="#DEDEDE" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" bordercolor="#808080">
&nbsp;&nbsp;<img src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif">&nbsp;<font size="1" face="Verdana"><a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=13"  style="text-decoration: none">Movie&nbsp;Monsters</a></font></td>
</tr>
<tr>
<td width="100%" valign="top" bgcolor="#DEDEDE" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" bordercolor="#808080">
&nbsp;&nbsp;<img src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif">&nbsp;<font size="1" face="Verdana"><a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=14"  style="text-decoration: none">Tolkien&nbsp;Creatures</a></font></td>
</tr>
<tr>
<td width="100%" valign="middle" style="border-left-width: 1; border-right-width: 1; border-top-style: solid; border-top-width: 1; border-bottom-style: solid; border-bottom-width: 1" height=18>
<b>&nbsp;<a href="http://www.zoo-tek.com/forums/works/browse.php?opt=browse&catid=17" style="text-decoration: none"><font color="#008000">Zoo Tek Zoo Guide</font></a></b></td>
</tr>
 </td>
                               </tr>
                             </table>
                             </td>
                           </tr>
                         </table>
                         </center>
                       </div>
                       </td>
                       <td valign="top">&nbsp;<div align="right">
                         <table border="0" cellpadding="0" cellspacing="0" style="border-collapse: collapse; padding-left:5px;" bordercolor="#111111" width="98%" id="AutoNumber23">
                           <tr>
                             <td width="100%" valign="top"> <!-- &nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=49"><font face="Arial" size="2" color="#000080">Short Tailed Albatro...</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=59"><font face="Arial" size="2" color="#000080">Oceanic/Aquatic Anim...</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=974"><font face="Arial" size="2" color="#000080">Dodo</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=975"><font face="Arial" size="2" color="#000080">Reunion Solitaire</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=1247"><font face="Arial" size="2" color="#000080">Common Goral</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=1268"><font face="Arial" size="2" color="#000080">Myotonic Goat</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=1808"><font face="Arial" size="2" color="#000080">Sind Sparrow</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=1866"><font face="Arial" size="2" color="#000080">Welcome to the Zoo T...</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=2095"><font face="Arial" size="2" color="#000080">Curupira</font></a><font face="Arial" size="2" color="#808080"></font><br>&nbsp;<img border=0 src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/_inactive.gif">&nbsp;<a href="browse.php?mod=article&opt=view&id=2144"><font face="Arial" size="2" color="#000080">Snowstalker</font></a><font face="Arial" size="2" color="#808080"></font><br> --> </td>
                           </tr>
                           <tr>
                  <td width="100%" bgcolor="#FFFFFF" height="37">
                  <font face="Verdana" size="2">&nbsp;&nbsp;<br>
                  <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/AcctInfo.gif" width="20" height="18"> 
                  Member Login</font></td>
                </tr>
                <tr>
                  <td width="100%" bgcolor="#FFFFFF" height="61">
                  User:
                  <input type="text" name="username" size="19" style="font-size: 8pt; font-family: Verdana"><br>
                  Pass:
                  <input type="password" name="password" size="10" style="font-size: 8pt; font-family: Verdana">&nbsp;
                  <input type="button" value="Login" name="B1" style="font-size: 8pt; font-family: Verdana" onclick="loginbox()"><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
                  <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif" width="6" height="6">
                  <a href="{%25url_php%25}/browse.php?mod=lostpwd">Lost Password</a>
<br />
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
                  <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/cnet/_active.gif" width="6" height="6">
                  <a href="{%25url_php%25}/browse.php?mod=signup">New Account</a>
</td>
                </tr>

                           <tr>
                             <td width="100%" valign="top">&nbsp;</td>
                           </tr>
                           <tr>
                             <td width="100%" valign="top">
                 <!-- <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/front/main_anet_affiliates.gif" width="166" height="20"> --> <br /><br /><br /> </td>
                           </tr>
                           <tr>
                             <td width="100%" valign="top">
                <!--  <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/banners/linuxmaxll.gif" width="140" height="33"> --> <br /><br /><br /> </td>
                           </tr>
                           <tr>
                             <td width="100%" valign="top">
                 <!-- <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/banners/techiest.gif" width="140" height="79"> --> <br /><br /><br /> </td>
                           </tr>
                           <tr>
                             <td width="100%" valign="top">
                 <!-- <img border="0" src="http://www.zoo-tek.com/forums/works/skins/metallic/gfx/banners/foxservll.gif" width="140" height="91"> --> <br /><br /><br /> </td>
                           </tr>
                           <tr>
                             <td width="100%" valign="top">&nbsp;</td>
                           </tr>
                           <tr>
                             <td width="100%" valign="top" align="center" style="padding-left:5px;">Copyrighted 2004<br />Professor Paul<br />& Zoo-Tek.com
 </td>
                           </tr>
                         </table>
                       </div>
                       </td>
                     </tr>
                   </table>
                 </div>
                 </td>
               </tr>
               </table>
             </center>
           </div>
      <script>
      function loginbox(){document.location='index.php?action=login&username='+document.all.username.value+'&opt=o0o&password='+document.all.password.value;}
           </script>

      </body>
      </html>