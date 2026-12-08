import mongoose from 'mongoose';

const connectDB = async () => {
  await mongoose.connect(process.env.CONNECTION_STRING, { dbName: 'AppData' });
  console.log('Connected to MongoDB');
};

export default connectDB;
