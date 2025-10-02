// static/js/index.js

document.addEventListener('DOMContentLoaded', function () {
    const voteModal = new bootstrap.Modal(document.getElementById('voteModal'));
    const candidateCards = document.querySelectorAll('.each-info');

    const modalCandidateNumber = document.getElementById('candidateNumber');
    const modalCandidateName = document.getElementById('candidateName');

    const step1 = document.getElementById('step1');
    const step2 = document.getElementById('step2');
    const loadingDiv = document.getElementById('loading');
    
    const formStep1 = document.getElementById('formStep1');
    const formStep2 = document.getElementById('formStep2');

    const inputName = document.getElementById('inputName');
    const inputNis = document.getElementById('inputNis');
    const inputOtp = document.getElementById('inputOtp');
    
    let selectedCandidateId = null;

    // Menampilkan alert
    const showAlert = (message, type) => {
        const wrapper = document.createElement('div');
        wrapper.innerHTML = [
            `<div class="alert alert-${type} alert-dismissible" role="alert">`,
            `   <div>${message}</div>`,
            '   <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>',
            '</div>'
        ].join('');
        document.getElementById('alert-placeholder').append(wrapper);
    };

    // Reset modal ke state awal
    const resetModal = () => {
        step1.style.display = 'block';
        step2.style.display = 'none';
        loadingDiv.style.display = 'none';
        formStep1.reset();
        formStep2.reset();
    };
    
    document.getElementById('voteModal').addEventListener('hidden.bs.modal', resetModal);

    // Event listener untuk setiap kartu kandidat
    // static/js/index.js (hanya bagian event listener yang perlu diubah)
    candidateCards.forEach(card => {
        card.addEventListener('click', function (event) {
            // jika yang diklik adalah link visi misi, jangan buka modal
            if (event.target && event.target.classList.contains('redirect')) {
                return;
            }
            selectedCandidateId = this.dataset.number;
            const candidateName = this.dataset.name;
        
            modalCandidateNumber.textContent = selectedCandidateId;
            modalCandidateName.textContent = candidateName;
        
            voteModal.show();
        });
    });


    // Handle submit form step 1 (Nama & NIS)
    formStep1.addEventListener('submit', async function(event) {
        event.preventDefault();
        loadingDiv.style.display = 'block';
        step1.style.display = 'none';

        const data = {
            name: inputName.value,
            nis: inputNis.value,
        };

        try {
            const response = await fetch('/start-vote', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (response.ok) {
                step2.style.display = 'block';
            } else {
                showAlert(result.message, 'danger');
                step1.style.display = 'block';
                voteModal.hide();
            }
        } catch (error) {
            showAlert('Terjadi kesalahan jaringan. Coba lagi.', 'danger');
            step1.style.display = 'block';
        } finally {
            loadingDiv.style.display = 'none';
        }
    });

    // Handle submit form step 2 (OTP)
    formStep2.addEventListener('submit', async function(event) {
        event.preventDefault();
        loadingDiv.style.display = 'block';
        step2.style.display = 'none';

        const data = {
            nis: inputNis.value,
            otp: inputOtp.value,
            candidate_id: selectedCandidateId
        };
        
        try {
            const response = await fetch('/verify-otp', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (response.ok) {
                showAlert(result.message, 'success');
            } else {
                showAlert(result.message, 'danger');
            }
            
        } catch (error) {
            showAlert('Terjadi kesalahan jaringan. Coba lagi.', 'danger');
        } finally {
            loadingDiv.style.display = 'none';
            voteModal.hide();
        }
    });
});