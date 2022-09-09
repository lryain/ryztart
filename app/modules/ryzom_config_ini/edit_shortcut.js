function showPassword(input_id) {
	var e = document.getElementById(input_id);
	if (e.type === "password") {
		e.type = "text";
	} else {
		e.type = "password";
	}
}
