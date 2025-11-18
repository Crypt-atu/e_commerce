from django.shortcuts import render

# Create your views here.
def home_view(request):
    return render(request, 'overview/home.html')

def about_view(request):
    return render(request, "overview/about.html")

def contact_view(request):
    return render(request, 'overview/contact.html')