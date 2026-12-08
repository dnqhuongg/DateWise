import {Locations} from '../models/locationModel.js';

const getLocations = async () => {
    const importedLocations = await Locations.db.collection('LOCATION').find().toArray();
    if (importedLocations.length === 0) {
        return Locations.find().exec();
    }

    return importedLocations.map((location) => ({
        _id: location._id,
        name: location.LOC_NAME,
        address: location.LOC_FADDRESS,
        district: location.LOC_DISTRICT,
        tag: location.LOC_TAG,
        phone: location.LOC_PHONE,
        rating: location.LOC_RATING,
        reviews: location.LOC_REVIEWS,
        price: location.LOC_PRICE,
        description: location.LOC_DESCR,
        site: location.LOC_SITE,
        photo: location.LOC_PHOTO,
        logo: location.LOC_LOGO,
        link: location.LOC_LINK,
    }));
};

export { getLocations };
