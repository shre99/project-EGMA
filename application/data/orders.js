
const lensTypes = [
    "Single Vision",
    "Progressive",
    "Bifocal",
    "Office"
];

const orderStatuses = [
    "New",
    "Processing",
    "Dispatched",
    "Delivered",
    "Cancelled"
];

const stores = [
    "Bangalore Central",
    "Mangalore Store",
    "Mysore Store",
    "Udupi Store",
    "Bangalore South",
    "Hubli Store",
    "Manipal Store",
    "Chennai Central"
];

// Generate 500 dummy orders
const orders = Array.from({ length: 500 }, (_, index) => {

    const orderDate = new Date(
        Date.now() - index * 60 * 60 * 1000
    );

    return {
        orderId: `EGMA${1001 + index}`,

        lensType: lensTypes[index % lensTypes.length],

        status: orderStatuses[index % orderStatuses.length],

        store: stores[index % stores.length],

        timestamp: orderDate
    };

});
