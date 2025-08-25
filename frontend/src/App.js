import React, { useState, useEffect } from "react";
import axios from "axios";
import "./App.css";
import { Capacitor } from '@capacitor/core';
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "./components/ui/card";
import { Badge } from "./components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "./components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./components/ui/select";
import { Label } from "./components/ui/label";
import { Textarea } from "./components/ui/textarea";
import { toast } from "sonner";
import { Toaster } from "./components/ui/sonner";
import { Search, Plus, Star, TrendingUp, FolderOpen, Gamepad2, Sparkles, Filter, Grid3x3, List } from "lucide-react";

// Configure API URL for different platforms
const getBackendURL = () => {
  if (Capacitor.isNativePlatform()) {
    // For native mobile app, use the production URL
    return "https://cardvault-1.preview.emergentagent.com";
  } else {
    // For web, use the environment variable or current origin
    return process.env.REACT_APP_BACKEND_URL || window.location.origin;
  }
};

const BACKEND_URL = getBackendURL();
const API = `${BACKEND_URL}/api`;

function App() {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [selectedGame, setSelectedGame] = useState("all");
  const [selectedLanguage, setSelectedLanguage] = useState("en");
  const [loading, setLoading] = useState(false);
  const [collections, setCollections] = useState([]);
  const [currentCollection, setCurrentCollection] = useState(null);
  const [cardSets, setCardSets] = useState([]);
  const [selectedSet, setSelectedSet] = useState(null);
  const [viewMode, setViewMode] = useState("grid");
  const [loadingSets, setLoadingSets] = useState(false);
  const [activeTab, setActiveTab] = useState("search");
  
  const switchToTab = (tabName) => {
    console.log('Switching to tab:', tabName);
    setActiveTab(tabName);
    
    if (tabName === "sets" && cardSets.length === 0 && !loadingSets) {
      console.log('Auto-loading sets for sets tab');
      setTimeout(() => loadCardSets(), 100); // Small delay to ensure state is updated
    }
  };
  
  const [newCollection, setNewCollection] = useState({
    name: "",
    description: ""
  });

  const gameTypes = {
    pokemon: { name: "Pokémon", color: "bg-yellow-500" },
    yugioh: { name: "Yu-Gi-Oh!", color: "bg-purple-500" },
    mtg: { name: "Magic: The Gathering", color: "bg-blue-500" }
  };

  const languageOptions = {
    en: { name: "English", flag: "🇺🇸" },
    ko: { name: "한국어", flag: "🇰🇷" },
    de: { name: "Deutsch", flag: "🇩🇪" },
    ja: { name: "日本語", flag: "🇯🇵" }
  };

  useEffect(() => {
    let isMounted = true;
    
    const loadInitialData = async () => {
      if (isMounted) {
        await loadCollections();
      }
    };
    
    loadInitialData();
    
    // Add mobile-specific configurations
    if (Capacitor.isNativePlatform()) {
      console.log('Running on native platform');
      // Hide splash screen after app loads
      import('@capacitor/splash-screen').then(({ SplashScreen }) => {
        SplashScreen.hide();
      });
    }
    
    return () => {
      isMounted = false;
    };
  }, []);

  const loadCollections = async () => {
    try {
      const response = await axios.get(`${API}/collections`);
      setCollections(response.data.collections || []);
    } catch (error) {
      toast.error("Failed to load collections");
    }
  };

  const loadCardSets = async () => {
    if (loadingSets) return; // Prevent duplicate calls
    
    setLoadingSets(true);
    try {
      console.log('Starting card sets load...');
      
      const response = await fetch(`${API}/sets`, {
        method: 'GET',
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json'
        }
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      console.log('Sets data received:', data);
      
      if (data && data.sets) {
        setCardSets(data.sets);
        console.log('Successfully loaded', data.sets.length, 'card sets');
        toast.success(`Loaded ${data.sets.length} card sets!`);
      } else {
        console.log('No sets in response');
        setCardSets([]);
      }
    } catch (error) {
      console.error('Card sets loading failed:', error);
      toast.error(`Failed to load card sets: ${error.message}`);
      setCardSets([]);
    } finally {
      setLoadingSets(false);
    }
  };

  const searchCards = async () => {
    console.log("searchCards function called!");
    console.log("searchQuery:", searchQuery);
    
    if (!searchQuery.trim()) {
      console.log("Empty search query, showing error");
      toast.error("Please enter a search term");
      return;
    }

    console.log("Starting search for:", searchQuery);
    console.log("API URL:", API);
    console.log("Selected game:", selectedGame);

    setLoading(true);
    try {
      console.log("Making API request...");
      const response = await axios.get(`${API}/cards/search`, {
        params: {
          query: searchQuery,
          game: selectedGame === "all" ? undefined : selectedGame,
          language: selectedLanguage,
          limit: 20
        },
        timeout: 15000 // 15 second timeout for search
      });
      console.log("Search response:", response.data);
      setSearchResults(response.data.cards || []);
      console.log("Search results set:", response.data.cards?.length || 0);
      toast.success(`Found ${response.data.cards?.length || 0} cards`);
    } catch (error) {
      console.error("Search error:", error);
      if (error.code === 'ECONNABORTED') {
        toast.error("Search timed out. Please try a simpler search term.");
      } else {
        toast.error("Search failed. Please try again.");
      }
      setSearchResults([]);
    } finally {
      console.log("Setting loading to false");
      setLoading(false);
    }
  };

  const createCollection = async () => {
    if (!newCollection.name.trim()) {
      toast.error("Collection name is required");
      return;
    }

    try {
      await axios.post(`${API}/collection`, newCollection);
      toast.success("Collection created successfully!");
      setNewCollection({ name: "", description: "" });
      loadCollections();
    } catch (error) {
      toast.error("Failed to create collection");
    }
  };

  const addCardToCollection = async (card, collectionId) => {
    if (!collectionId) {
      toast.error("Please select a collection first");
      return;
    }

    try {
      await axios.post(`${API}/collection/${collectionId}/cards`, {
        card: card,
        quantity: 1,
        condition: "Near Mint"
      });
      toast.success(`Added ${card.name} to collection!`);
    } catch (error) {
      toast.error("Failed to add card to collection");
    }
  };

  const formatPrice = (price) => {
    if (!price) return "N/A";
    return `$${price.toFixed(2)}`;
  };

  const CardComponent = ({ card }) => (
    <Card className="group hover:shadow-xl transition-all duration-300 hover:scale-105 bg-gradient-to-br from-white to-gray-50 border-2 hover:border-indigo-300">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-lg font-bold text-gray-800 group-hover:text-indigo-700 transition-colors">
              {card.name}
            </CardTitle>
            <CardDescription className="text-sm text-gray-600 mt-1">
              {card.set_name} • #{card.number}
              {card.additional_info?.language && card.additional_info.language !== "en" && (
                <span className="ml-2 text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                  {languageOptions[card.additional_info.language]?.flag} {languageOptions[card.additional_info.language]?.name}
                </span>
              )}
            </CardDescription>
          </div>
          <Badge className={`${gameTypes[card.game]?.color || "bg-gray-500"} text-white`}>
            {gameTypes[card.game]?.name || card.game}
          </Badge>
        </div>
      </CardHeader>
      
      <CardContent>
        <div className="space-y-4">
          {card.image_url && (
            <div className="relative overflow-hidden rounded-lg bg-gradient-to-br from-indigo-50 to-purple-50 p-4">
              <img 
                src={card.image_url} 
                alt={card.name}
                className="w-full h-48 object-contain rounded-lg transition-transform group-hover:scale-110"
                onError={(e) => {
                  e.target.style.display = 'none';
                }}
              />
            </div>
          )}
          
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-700">Rarity:</span>
              <Badge variant="outline" className="text-xs">
                {card.rarity || "Unknown"}
              </Badge>
            </div>
            
            {card.pricing?.market_price && (
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700">Market Price:</span>
                <span className="font-bold text-green-600 text-lg">
                  {formatPrice(card.pricing.market_price)}
                </span>
              </div>
            )}
          </div>
          
          <div className="pt-3 border-t">
            <Dialog>
              <DialogTrigger asChild>
                <Button className="w-full bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white">
                  <Plus className="w-4 h-4 mr-2" />
                  Add to Collection
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Add to Collection</DialogTitle>
                </DialogHeader>
                <div className="space-y-4">
                  <div>
                    <Label>Select Collection</Label>
                    <Select onValueChange={setCurrentCollection}>
                      <SelectTrigger>
                        <SelectValue placeholder="Choose a collection" />
                      </SelectTrigger>
                      <SelectContent>
                        {collections.map(collection => (
                          <SelectItem key={collection.id} value={collection.id}>
                            {collection.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <Button 
                    onClick={() => addCardToCollection(card, currentCollection)}
                    className="w-full"
                  >
                    Add Card
                  </Button>
                </div>
              </DialogContent>
            </Dialog>
          </div>
        </div>
      </CardContent>
    </Card>
  );

  const searchCardsBySet = async (setId, gameName) => {
    try {
      setLoading(true);
      console.log('Searching cards in set:', setId, 'for game:', gameName);
      
      // Search for cards in this specific set - use any query to get all cards in set
      const response = await axios.get(`${API}/cards/search`, {
        params: {
          query: "a",  // Short query to get cards in set
          game: gameName,
          set_id: setId,
          limit: 50
        },
        timeout: 15000
      });
      
      setSearchResults(response.data.cards || []);
      
      // Switch to search tab to show results
      setActiveTab("search");
      
      toast.success(`Found ${response.data.cards?.length || 0} cards in set`);
    } catch (error) {
      console.error('Set search error:', error);
      if (error.code === 'ECONNABORTED') {
        toast.error("Set search timed out. Please try again.");
      } else {
        toast.error("Failed to search cards in set");
      }
    } finally {
      setLoading(false);
    }
  };

  const SetCard = ({ cardSet }) => (
    <Card 
      className="group hover:shadow-lg transition-all duration-300 hover:scale-105 cursor-pointer"
      onClick={() => searchCardsBySet(cardSet.id, cardSet.game)}
    >
      <CardHeader>
        <div className="flex items-start justify-between">
          <div>
            <CardTitle className="text-lg font-semibold">{cardSet.name}</CardTitle>
            <CardDescription>{cardSet.series}</CardDescription>
          </div>
          <Badge className={`${gameTypes[cardSet.game]?.color || "bg-gray-500"} text-white`}>
            {gameTypes[cardSet.game]?.name}
          </Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-2">
          <div className="flex justify-between text-sm">
            <span>Total Cards:</span>
            <span className="font-medium">{cardSet.total_cards || "Unknown"}</span>
          </div>
          <div className="flex justify-between text-sm">
            <span>Release Date:</span>
            <span className="font-medium">{cardSet.release_date || "Unknown"}</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-indigo-50 to-purple-50">
      <Toaster />
      
      {/* Hero Section */}
      <div className="relative h-96 bg-gradient-to-r from-indigo-900 via-purple-900 to-pink-900 overflow-hidden">
        <div 
          className="absolute inset-0 bg-cover bg-center opacity-30"
          style={{
            backgroundImage: "url('https://images.unsplash.com/photo-1613771404784-3a5686aa2be3')"
          }}
        />
        <div className="relative z-10 h-full flex items-center justify-center text-center text-white px-4">
          <div className="max-w-4xl">
            <h1 className="text-5xl md:text-7xl font-bold mb-6 bg-gradient-to-r from-yellow-400 via-pink-400 to-purple-400 bg-clip-text text-transparent">
              CardVault
            </h1>
            <p className="text-xl md:text-2xl font-light mb-8 text-indigo-100">
              Your Ultimate Trading Card Collection Manager
            </p>
            <div className="flex flex-wrap justify-center gap-4 text-sm md:text-base">
              <div className="flex items-center gap-2 bg-white/20 backdrop-blur-sm rounded-full px-4 py-2">
                <Gamepad2 className="w-5 h-5" />
                <span>Pokémon • Yu-Gi-Oh! • Magic</span>
              </div>
              <div className="flex items-center gap-2 bg-white/20 backdrop-blur-sm rounded-full px-4 py-2">
                <TrendingUp className="w-5 h-5" />
                <span>Live Market Prices</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Manual Tab Navigation */}
        <div className="grid w-full grid-cols-3 bg-white/80 backdrop-blur-sm border border-indigo-200 rounded-lg p-1 mb-8">
          <button 
            onClick={() => handleTabChange("search")}
            className={`flex items-center justify-center gap-2 py-3 px-4 rounded-md transition-all ${
              activeTab === "search" 
                ? "bg-white shadow-sm text-indigo-600 font-medium" 
                : "text-gray-600 hover:text-indigo-600"
            }`}
          >
            <Search className="w-4 h-4" />
            Search Cards
          </button>
          <button 
            onClick={() => handleTabChange("collections")}
            className={`flex items-center justify-center gap-2 py-3 px-4 rounded-md transition-all ${
              activeTab === "collections" 
                ? "bg-white shadow-sm text-indigo-600 font-medium" 
                : "text-gray-600 hover:text-indigo-600"
            }`}
          >
            <FolderOpen className="w-4 h-4" />
            My Collections
          </button>
          <button 
            onClick={() => handleTabChange("sets")}
            className={`flex items-center justify-center gap-2 py-3 px-4 rounded-md transition-all ${
              activeTab === "sets" 
                ? "bg-white shadow-sm text-indigo-600 font-medium" 
                : "text-gray-600 hover:text-indigo-600"
            }`}
          >
            <Sparkles className="w-4 h-4" />
            Browse Sets
          </button>
        </div>

        {/* Tab Content */}
        <div className="space-y-8">
          {console.log('Current activeTab:', activeTab)}
          
          {/* Search Tab Content */}
          {activeTab === "search" && (
            <div className="space-y-6">
            {/* Search Section */}
            <Card className="bg-white/80 backdrop-blur-sm border-indigo-200">
              <CardHeader>
                <CardTitle className="text-2xl font-bold text-gray-800 flex items-center gap-2">
                  <Search className="w-6 h-6 text-indigo-600" />
                  Search Trading Cards
                </CardTitle>
                <CardDescription>
                  Search across Pokémon, Yu-Gi-Oh!, and Magic: The Gathering cards in multiple languages
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex flex-col md:flex-row gap-4">
                  <div className="flex-1">
                    <Input
                      placeholder="Enter card name (e.g., Charizard, Blue-Eyes White Dragon, Lightning Bolt)"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      onKeyPress={(e) => e.key === 'Enter' && searchCards()}
                      className="text-lg py-3"
                    />
                  </div>
                  <div className="flex gap-2">
                    <Select value={selectedGame} onValueChange={setSelectedGame}>
                      <SelectTrigger className="w-48">
                        <SelectValue placeholder="All Games" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All Games</SelectItem>
                        <SelectItem value="pokemon">Pokémon</SelectItem>
                        <SelectItem value="yugioh">Yu-Gi-Oh!</SelectItem>
                        <SelectItem value="mtg">Magic: The Gathering</SelectItem>
                      </SelectContent>
                    </Select>
                    <Select value={selectedLanguage} onValueChange={setSelectedLanguage}>
                      <SelectTrigger className="w-40">
                        <SelectValue placeholder="Language" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="en">
                          <span className="flex items-center gap-2">
                            <span>🇺🇸</span>
                            <span>English</span>
                          </span>
                        </SelectItem>
                        <SelectItem value="ko">
                          <span className="flex items-center gap-2">
                            <span>🇰🇷</span>
                            <span>한국어</span>
                          </span>
                        </SelectItem>
                        <SelectItem value="de">
                          <span className="flex items-center gap-2">
                            <span>🇩🇪</span>
                            <span>Deutsch</span>
                          </span>
                        </SelectItem>
                        <SelectItem value="ja">
                          <span className="flex items-center gap-2">
                            <span>🇯🇵</span>
                            <span>日本語</span>
                          </span>
                        </SelectItem>
                      </SelectContent>
                    </Select>
                    <Button 
                      onClick={searchCards} 
                      disabled={loading}
                      className="bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 px-8"
                    >
                      {loading ? "Searching..." : "Search"}
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Search Results */}
            {searchResults.length > 0 && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-2xl font-bold text-gray-800">
                    Search Results ({searchResults.length})
                  </h3>
                  <div className="flex gap-2">
                    <Button
                      variant={viewMode === "grid" ? "default" : "outline"}
                      size="sm"
                      onClick={() => setViewMode("grid")}
                    >
                      <Grid3x3 className="w-4 h-4" />
                    </Button>
                    <Button
                      variant={viewMode === "list" ? "default" : "outline"}
                      size="sm"
                      onClick={() => setViewMode("list")}
                    >
                      <List className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
                
                <div className={viewMode === "grid" 
                  ? "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6" 
                  : "space-y-4"
                }>
                  {searchResults.map((card, index) => (
                    <CardComponent key={`${card.external_id}-${index}`} card={card} />
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Collections Tab Content */}
        {activeTab === "collections" && (
          <div className="space-y-6">
            {/* Create Collection */}
            <Card className="bg-white/80 backdrop-blur-sm border-indigo-200">
              <CardHeader>
                <CardTitle className="text-2xl font-bold text-gray-800 flex items-center gap-2">
                  <Plus className="w-6 h-6 text-indigo-600" />
                  Create New Collection
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="collection-name">Collection Name</Label>
                    <Input
                      id="collection-name"
                      placeholder="My Awesome Collection"
                      value={newCollection.name}
                      onChange={(e) => setNewCollection({...newCollection, name: e.target.value})}
                    />
                  </div>
                  <div>
                    <Label htmlFor="collection-description">Description</Label>
                    <Textarea
                      id="collection-description"
                      placeholder="Description of your collection..."
                      value={newCollection.description}
                      onChange={(e) => setNewCollection({...newCollection, description: e.target.value})}
                      rows={3}
                    />
                  </div>
                </div>
                <Button onClick={createCollection} className="bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700">
                  <Plus className="w-4 h-4 mr-2" />
                  Create Collection
                </Button>
              </CardContent>
            </Card>

            {/* Collections Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {collections.map(collection => (
                <Card key={collection.id} className="group hover:shadow-lg transition-all duration-300 hover:scale-105 bg-white/80 backdrop-blur-sm">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Star className="w-5 h-5 text-yellow-500" />
                      {collection.name}
                    </CardTitle>
                    <CardDescription>{collection.description}</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-2">
                      <div className="flex justify-between text-sm">
                        <span>Total Cards:</span>
                        <span className="font-medium">{collection.cards?.length || 0}</span>
                      </div>
                      <div className="flex justify-between text-sm">
                        <span>Total Value:</span>
                        <span className="font-bold text-green-600">
                          {formatPrice(collection.total_value)}
                        </span>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        )}

        {/* Sets Tab Content */}
        {activeTab === "sets" && (
          <div className="space-y-6">
            <Card className="bg-white/80 backdrop-blur-sm border-indigo-200">
              <CardHeader>
                <CardTitle className="text-2xl font-bold text-gray-800 flex items-center gap-2">
                  <Sparkles className="w-6 h-6 text-indigo-600" />
                  Browse Card Sets
                </CardTitle>
                <CardDescription>
                  Explore complete sets from all supported games
                </CardDescription>
                <div className="pt-2">
                  <Button 
                    onClick={loadCardSets}
                    disabled={loadingSets}
                    className="bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700"
                  >
                    {loadingSets ? "Loading..." : "Load Card Sets"}
                  </Button>
                </div>
              </CardHeader>
            </Card>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {console.log('Rendering sets, cardSets length:', cardSets.length)}
              {loadingSets ? (
                <div className="col-span-full text-center py-8">
                  <p className="text-gray-500 text-lg">Loading card sets...</p>
                </div>
              ) : cardSets.length === 0 ? (
                <div className="col-span-full text-center py-8">
                  <p className="text-gray-500 text-lg">Click "Load Card Sets" to browse available sets</p>
                </div>
              ) : (
                cardSets.map((cardSet, index) => (
                  <SetCard key={`${cardSet.id}-${index}`} cardSet={cardSet} />
                ))
              )}
            </div>
          </div>
        )}
        
        </div>
      </div>
    </div>
  );
}

export default App;