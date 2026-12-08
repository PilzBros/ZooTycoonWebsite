// Send Friend

function sendFriend( sender, receiver, receiverEmail ) {
	var subject, body;
	subject = "Check out the Zoo Tycoon 2 Marine Mania Photo Quest";
	body = "Dive into Zoo Tycoon 2: Marine Mania, the latest expansion pack for Zoo Tycoon 2, and become a zoo tycoon on land and in water! For more details about this and many other Zoo Tycoon related news, visit http://www.zootycoon.com today.";
	body = "Hi " + receiver + ",%0A%0A" + body + "%0A%0A-" + sender;

	url = "mailto:" + receiverEmail + "?subject=" + subject + "&body=" + body;	
	window.open( url, "_self" );
}

