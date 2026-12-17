document.addEventListener("DOMContentLoaded", function () {

    const profileButton =
        document.getElementById("profileButton");

    const profileDropdown =
        document.getElementById("profileDropdown");

    const sidebar =
        document.getElementById("sidebar");

    const sidebarToggle =
        document.getElementById("sidebarToggle");

    const sidebarOverlay =
        document.getElementById("sidebarOverlay");


    // Profile Dropdown

    function closeDropdown() {

        profileDropdown.classList.remove("show");

        profileButton.setAttribute(
            "aria-expanded",
            "false"
        );

    }


    if (profileButton && profileDropdown) {

        profileButton.addEventListener("click", function () {

            const isOpen =
                profileDropdown.classList.toggle("show");

            profileButton.setAttribute(
                "aria-expanded",
                String(isOpen)
            );

        });


        document.addEventListener("click", function (event) {

            if (
                !profileButton.contains(event.target) &&
                !profileDropdown.contains(event.target)
            ) {

                closeDropdown();

            }

        });


        document.addEventListener("keydown", function (event) {

            if (
                event.key === "Escape" &&
                profileDropdown.classList.contains("show")
            ) {

                closeDropdown();

                profileButton.focus();

            }

        });

    }


    // Responsive Sidebar

    if (sidebarToggle && sidebar && sidebarOverlay) {

        sidebarToggle.addEventListener("click", function () {

            sidebar.classList.toggle("open");

            sidebarOverlay.classList.toggle("show");

        });


        sidebarOverlay.addEventListener("click", function () {

            sidebar.classList.remove("open");

            sidebarOverlay.classList.remove("show");

        });

    }

});



/* =========================================
   WASTE CATEGORY MANAGEMENT
========================================= */

document.addEventListener("DOMContentLoaded", function () {

    const modal =
        document.getElementById("categoryModal");

    // Only execute on the category page

    if (!modal) return;

    const addButton =
        document.getElementById("addCategoryButton");

    const closeButton =
        document.getElementById("closeCategoryModal");

    const cancelButton =
        document.getElementById("cancelCategoryModal");

    const form =
        document.getElementById("categoryForm");

    const title =
        document.getElementById("categoryModalTitle");

    const submitButton =
        document.getElementById("categorySubmitButton");

    const nameInput =
        document.getElementById("id_name");

    const activeInput =
        document.getElementById("id_is_active");


    // Open Modal

    function openModal() {

        if (!modal.open) {

            modal.showModal();

        }

        document.body.classList.add("modal-open");

        nameInput.focus();

    }


    // Close Modal

    function closeModal() {

        modal.close();

    }

    modal.addEventListener("close", function () {

        document.body.classList.remove("modal-open");

    });


    // Clear Previous Validation Errors

    function clearErrors() {

        modal.querySelectorAll(".errorlist").forEach(error => {

            error.remove();

        });

    }


    // Add Category

    addButton.addEventListener("click", function () {

        clearErrors();

        title.textContent = "Add new category";

        submitButton.textContent = "Create category";

        form.action = modal.dataset.createUrl;

        nameInput.value = "";

        activeInput.checked = true;

        openModal();

    });


    // Edit Category

    document.querySelectorAll(".edit-category-btn").forEach(button => {

        button.addEventListener("click", function () {

            clearErrors();

            title.textContent = "Edit category";

            submitButton.textContent = "Save changes";

            form.action = this.dataset.url;

            nameInput.value = this.dataset.name;

            activeInput.checked =
                this.dataset.active === "true";

            openModal();

        });

    });


    // Close Buttons

    closeButton.addEventListener("click", closeModal);

    cancelButton.addEventListener("click", closeModal);


    // Close Modal When Clicking Outside

    modal.addEventListener("click", function (event) {

        if (event.target !== modal) return;

        const rect = modal.getBoundingClientRect();

        const outside =
            event.clientX < rect.left ||
            event.clientX > rect.right ||
            event.clientY < rect.top ||
            event.clientY > rect.bottom;

        if (outside) {

            closeModal();

        }

    });


    // Reopen Modal After Server Validation Errors

    if (modal.dataset.open === "true") {

        openModal();

    }


    // Confirm Category Deactivation

    document.querySelectorAll(".category-toggle-form").forEach(form => {

        form.addEventListener("submit", function (event) {

            const action =
                this.querySelector('[name="action"]').value;

            const categoryName = this.dataset.name;

            if (action === "deactivate") {

                const confirmed = window.confirm(

                    `Deactivate "${categoryName}"?\n\n` +
                    "Citizens will no longer be able to select " +
                    "this category for new waste reports. " +
                    "Existing reports will remain unchanged."

                );

                if (!confirmed) {

                    event.preventDefault();

                }

            }

        });

    });

});
