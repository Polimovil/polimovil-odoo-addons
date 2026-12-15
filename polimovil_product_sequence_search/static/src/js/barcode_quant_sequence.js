/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import BarcodeQuantModel from "@stock_barcode/models/barcode_quant_model";

// Only physical inventory. Keep native grouping and the original line objects.
const collator = new Intl.Collator("es-AR", { sensitivity: "base", numeric: true });

function sequenceOf(line) {
    const sequence = line.product_id?.sequence;
    return typeof sequence === "number" && Number.isFinite(sequence)
        ? sequence
        : Number.POSITIVE_INFINITY;
}

function compareText(left, right) {
    return collator.compare(String(left ?? ""), String(right ?? ""));
}

function compareInventoryLines(left, right) {
    const leftLocation = left.location_id;
    const rightLocation = right.location_id;
    if (leftLocation?.id !== rightLocation?.id) {
        const locationOrder = compareText(
            leftLocation?.complete_name || leftLocation?.display_name || leftLocation?.name,
            rightLocation?.complete_name || rightLocation?.display_name || rightLocation?.name
        );
        if (locationOrder) {
            return locationOrder;
        }
        const idOrder = compareText(leftLocation?.id, rightLocation?.id);
        if (idOrder) {
            return idOrder;
        }
    }
    const leftSequence = sequenceOf(left);
    const rightSequence = sequenceOf(right);
    if (leftSequence !== rightSequence) {
        return leftSequence < rightSequence ? -1 : 1;
    }
    // Stable sort preserves native order between lots of the same product.
    return compareText(left.product_id?.default_code, right.product_id?.default_code);
}

patch(BarcodeQuantModel.prototype, {
    get groupedLines() {
        // The inherited getter performs grouping and native sort first.
        // Copy only the array: retain all references, virtual IDs and parent links.
        return [...super.groupedLines].sort(compareInventoryLines);
    },
});
