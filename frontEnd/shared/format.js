// shared display helper which loads after api.js on any page that shows order status.

// helper to format labels so that in_progress looks like In Progress
const STATUS_LABELS = {
    processing: "Processing",
    in_progress: "In Progress",
    ready: "Ready",
    out_for_delivery: "Out for Delivery",
    received: "Received",
    cancelled: "Cancelled",
};

function formatStatus(status) {
    return STATUS_LABELS[status] || status;
}