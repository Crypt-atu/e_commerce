from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Review
from .forms import ReviewForm
from apps.catalog.models import Product

def review_list(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    reviews = product.reviews.all()

    form = ReviewForm()

    return render(request, 'reviews/review_list.html', {
        'product': product,
        'reviews': reviews,
        'form': form,
    })

@login_required
def submit_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if request.method == 'POST':
        form = ReviewForm(request.POST)

        if form.is_valid():
            review, created = Review.objects.get_or_create(
                product=product,
                user=request.user,
                defaults=form.cleaned_data
            )

            if not created:
                # update existing review
                review.rating = form.cleaned_data['rating']
                review.comment = form.cleaned_data['comment']
                review.save()
                messages.success(request, "Review updated successfully.")
            else:
                messages.success(request, "Review submitted successfully.")

            return redirect('reviews:review_list', product_id=product.id)

    return redirect('reviews:review_list', product_id=product.id)
