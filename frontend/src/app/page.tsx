import React from 'react';

export default function Page() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center text-center px-4">
      <h1 className="text-5xl font-extrabold text-gray-900 mb-4">🏦 MicroFund</h1>
      <p className="text-xl text-gray-600 mb-8">
        Next.js Frontend Container is successfully linked through Nginx proxy.
      </p>
      <div className="flex flex-wrap justify-center gap-4">
        <a 
          href="/api/schema/swagger-ui/"
          className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-bold transition duration-200"
        >
          View OpenAPI Swagger Docs
        </a>
        <a 
          href="/admin/"
          className="px-6 py-3 bg-gray-600 hover:bg-gray-700 text-white rounded-lg font-bold transition duration-200"
        >
          Access Django Admin
        </a>
      </div>
    </div>
  );
}