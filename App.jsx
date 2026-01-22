import { useState } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from '@/contexts/AuthContext'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { LeafletMap } from '@/components/Map/LeafletMap'
import { InventoryTable } from '@/components/Inventory/InventoryTable'
import { PackageList } from '@/components/Tracking/PackageList'
import { ShipmentEstimator } from '@/components/Shipments/ShipmentEstimator'
import { usePackages } from '@/hooks/usePackages'
import { useLocations } from '@/hooks/useLocations'
import { Package, Map as MapIcon, Warehouse, TrendingUp } from 'lucide-react'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
})

function AppContent() {
  const [activeTab, setActiveTab] = useState('map')
  const { data: packages = [] } = usePackages()
  const { data: locations = [] } = useLocations()

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-purple-50 p-4">
      {/* Header */}
      <header className="mb-6">
        <Card className="card-brutal">
          <CardHeader>
            <CardTitle className="text-4xl font-bold flex items-center gap-3">
              <Package className="h-10 w-10 text-primary" />
              Medical Supplies Tracker
            </CardTitle>
          </CardHeader>
        </Card>
      </header>

      {/* Main Content */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-4 mb-6">
          <TabsTrigger value="map">
            <MapIcon className="mr-2 h-4 w-4" />
            Map
          </TabsTrigger>
          <TabsTrigger value="tracking">
            <Package className="mr-2 h-4 w-4" />
            Tracking
          </TabsTrigger>
          <TabsTrigger value="inventory">
            <Warehouse className="mr-2 h-4 w-4" />
            Inventory
          </TabsTrigger>
          <TabsTrigger value="estimator">
            <TrendingUp className="mr-2 h-4 w-4" />
            Estimator
          </TabsTrigger>
        </TabsList>

        {/* Map Tab */}
        <TabsContent value="map">
          <Card className="card-brutal">
            <CardHeader>
              <CardTitle className="text-2xl">Real-Time Package Tracking</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="h-[600px] w-full">
                <LeafletMap packages={packages} locations={locations} />
              </div>
              <div className="mt-4 flex gap-4">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded-full bg-yellow-300 border-2 border-black"></div>
                  <span className="text-sm font-bold">Pending</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded-full bg-blue-300 border-2 border-black"></div>
                  <span className="text-sm font-bold">In Transit</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded-full bg-red-300 border-2 border-black"></div>
                  <span className="text-sm font-bold">Delayed</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded-full bg-green-300 border-2 border-black"></div>
                  <span className="text-sm font-bold">Delivered</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Tracking Tab */}
        <TabsContent value="tracking">
          <PackageList />
        </TabsContent>

        {/* Inventory Tab */}
        <TabsContent value="inventory">
          <InventoryTable />
        </TabsContent>

        {/* Estimator Tab */}
        <TabsContent value="estimator">
          <ShipmentEstimator />
        </TabsContent>
      </Tabs>
    </div>
  )
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </QueryClientProvider>
  )
}

export default App
