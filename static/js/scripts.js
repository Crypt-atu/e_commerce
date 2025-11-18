function openTab(evt, tabName) {
  const contents = document.getElementsByClassName("tab-content");
  const tabs = document.getElementsByClassName("tab-btn");
  for (let i = 0; i < contents.length; i++) contents[i].style.display = "none";
  for (let i = 0; i < tabs.length; i++) tabs[i].classList.remove("active");
  document.getElementById(tabName).style.display = "block";
  evt.currentTarget.classList.add("active");
}
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("description").style.display = "block";
});