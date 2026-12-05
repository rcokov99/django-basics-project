from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from reviews.forms import ReviewForm
from reviews.models import Review
from specialists.models import Doctor


@login_required
def review_create_view(request, doctor_pk):
    doctor = get_object_or_404(Doctor, pk=doctor_pk)

    if Review.objects.filter(doctor=doctor, author=request.user).exists():
        messages.error(request, 'You have already submitted a review for this doctor.')
        return redirect('specialists:doctor-detail', pk=doctor.pk)

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.doctor = doctor
            review.author = request.user
            try:
                with transaction.atomic():
                    review.save()
            except IntegrityError:
                messages.error(request, 'You have already submitted a review for this doctor.')
            else:
                messages.success(request, 'Your review has been submitted.')
            return redirect('specialists:doctor-detail', pk=doctor.pk)
    else:
        form = ReviewForm()

    context = {
        'form': form,
        'doctor': doctor,
    }
    return render(request, 'reviews/review_form.html', context)
